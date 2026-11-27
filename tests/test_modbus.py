"""Concurrency and cancellation on the actual executor-based Modbus worker."""

import asyncio
import threading
from unittest.mock import Mock

import pytest
import thermia_genesis_modbus
import thermia_genesis_modbus.const as thermiaconst
from custom_components.thermiagenesis import modbus
from pyModbusTCP.constants import MB_EXCEPT_ERR
from thermia_genesis_modbus import ThermiaConnectionError


class BlockingThermia:
    """A synchronous socket operation inside the library's coroutine API."""

    def __init__(self, *args, **kwargs):
        self.started = threading.Event()
        self.release = threading.Event()
        self.events = []
        self._client = Mock()
        self._client.close.side_effect = lambda: self.events.append("close")
        self.thread = None

    async def async_update(self, only_registers=None):
        self.thread = threading.get_ident()
        self.events.append("read")
        self.started.set()
        assert self.release.wait(5), "The test did not release the simulated socket"
        self.events.append("read finished")
        return {key: 42 for key in only_registers}

    async def async_set(self, register, value):
        self.events.append(("write", register, value))


@pytest.fixture
def blocking_worker(hass, monkeypatch):
    simulated = BlockingThermia()
    monkeypatch.setattr(modbus, "ThermiaGenesis", BlockingThermia)
    worker = modbus.ThermiaModbusClient(hass, "192.0.2.10", 502, "inverter")
    worker._create_client = lambda: simulated
    return worker, simulated


async def test_socket_io_runs_off_loop_and_serializes_writes(blocking_worker):
    worker, pump = blocking_worker
    read = asyncio.create_task(worker.async_read(("test",)))
    try:
        assert await asyncio.to_thread(pump.started.wait, 2)
        assert pump.thread != threading.get_ident()
        write = asyncio.create_task(worker.async_write("setting", 19))
        await asyncio.sleep(0)
        assert pump.events == ["read"]
    finally:
        pump.release.set()
    assert await read == {"test": 42}
    await write
    assert pump.events == [
        "read",
        "read finished",
        "close",
        ("write", "setting", 19),
        "close",
    ]
    await worker.async_close()


@pytest.mark.parametrize("refuse_energy", [False, True])
async def test_real_library_decodes_new_registers_and_isolates_refused_blocks(
    hass, monkeypatch, refuse_energy
):
    socket = Mock()
    socket.is_open.return_value = True
    values = {157: 580, 158: 116, 331: 16, 332: 80, 333: 50, 334: 64}

    def read(address, count):
        if refuse_energy and address == 331:
            return None
        return [values.get(index, 0) for index in range(address, address + count)]

    socket.read_input_registers.side_effect = read
    socket.last_error.return_value = MB_EXCEPT_ERR
    socket.last_except_txt.return_value = "Illegal data address"
    monkeypatch.setattr(thermia_genesis_modbus, "ModbusClient", lambda *a, **kw: socket)
    registers = (
        thermiaconst.ATTR_INPUT_CURRENT_POWER_OUTPUT,
        thermiaconst.ATTR_INPUT_CURRENT_CONSUMED_POWER,
        thermiaconst.ATTR_INPUT_CONSUMED_ELECTRICAL_ENERGY,
        thermiaconst.ATTR_INPUT_DELIVERED_HEAT_ENERGY,
        thermiaconst.ATTR_INPUT_REPORTED_COP,
        thermiaconst.ATTR_INPUT_ENERGY_FROM_NATURAL_SOURCE,
    )
    worker = modbus.ThermiaModbusClient(hass, "192.0.2.10", 502, "inverter", delay=0)
    data = await worker.async_read(registers)
    assert data[registers[0]] == 5.8
    assert data[registers[1]] == 1.16
    if refuse_energy:
        assert all(register not in data for register in registers[2:])
    else:
        assert [data[register] for register in registers[2:]] == [16, 80, 5.0, 64]
    assert socket.read_input_registers.call_args_list[0].args == (157, 2)
    assert socket.read_input_registers.call_args_list[1].args == (331, 4)
    await worker.async_close()


async def test_cancellation_keeps_lock_until_socket_closes(blocking_worker):
    worker, pump = blocking_worker
    read = asyncio.create_task(worker.async_read(("test",)))
    try:
        assert await asyncio.to_thread(pump.started.wait, 2)
        read.cancel()
        with pytest.raises(asyncio.CancelledError):
            await read
        closing = asyncio.create_task(worker.async_close())
        await asyncio.sleep(0)
        assert not closing.done()
        assert worker._lock.locked()
    finally:
        pump.release.set()
    await closing
    assert pump.events == ["read", "read finished", "close"]
    with pytest.raises(ConnectionError, match="closing"):
        await worker.async_write("setting", 19)


async def test_failed_operation_always_closes_socket(hass, monkeypatch):
    class FailedThermia(BlockingThermia):
        async def async_update(self, only_registers=None):
            raise ThermiaConnectionError("Pump offline")

    pump = FailedThermia()
    monkeypatch.setattr(modbus, "ThermiaGenesis", FailedThermia)
    worker = modbus.ThermiaModbusClient(hass, "192.0.2.10", 502, "inverter")
    worker._create_client = lambda: pump
    with pytest.raises(ConnectionError, match="Pump offline"):
        await worker.async_read(("test",))
    pump._client.close.assert_called_once()
    await worker.async_close()
    assert not worker._lock.locked()
