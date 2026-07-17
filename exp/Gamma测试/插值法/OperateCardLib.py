"""TCON AUX helpers backed directly by gpu_aux.AuxPort.

TCON classes use the same constructor signature as gpu_aux.AuxPort:
    TconClass(kind, index=1, gpu_index=0, *, backend)
"""

from __future__ import annotations

from typing import Iterable, Optional, Union

from gpu_aux import AuxPort


def _as_bytes(data: Union[Iterable[int], bytes, bytearray]) -> bytes:
    return bytes(int(value) & 0xFF for value in data)


def _check_i2c_addr8(addr8: int) -> int:
    addr8 = int(addr8)
    if not 0 <= addr8 <= 0xFE or addr8 & 1:
        raise ValueError(f"I2C address must be an even 8-bit write address, got 0x{addr8:02X}")
    return addr8


def _i2c_write_reg(port: AuxPort, addr8: int, offset: int, data: Union[Iterable[int], bytes, bytearray]) -> None:
    port.i2c_write(_check_i2c_addr8(addr8), bytes([int(offset) & 0xFF]) + _as_bytes(data))


def _i2c_read_reg(port: AuxPort, addr8: int, offset: int, length: int) -> bytes:
    addr8 = _check_i2c_addr8(addr8)
    port.i2c_write(addr8, bytes([int(offset) & 0xFF]))
    return port.i2c_read(addr8, int(length))


def _i2c_write_byte(port: AuxPort, addr8: int, value: int) -> None:
    port.i2c_write(_check_i2c_addr8(addr8), bytes([int(value) & 0xFF]))


def _i2c_read_byte(port: AuxPort, addr8: int) -> int:
    return port.i2c_read(_check_i2c_addr8(addr8), 1)[0]


def parse_dpcd(read_data: bytes) -> dict:
    """Parse the first 16 bytes of DPCD capability data."""
    if len(read_data) < 16:
        raise ValueError("Insufficient DPCD data. Expected at least 16 bytes.")

    data = list(read_data)
    edp_version = {
        0x10: "1.0",
        0x11: "1.1",
        0x12: "1.2",
        0x13: "1.3",
        0x14: "1.4",
    }.get(data[0], "Unknown")
    link_rate = {
        0x06: "1.62Gbps/lane",
        0x0A: "2.7Gbps/lane",
        0x14: "5.4Gbps/lane",
        0x1E: "8.1Gbps/lane",
    }.get(data[1], "Unknown")
    link_count = {
        0x01: "1-lane",
        0x02: "2-lane",
        0x04: "4-lane",
    }.get(data[2] & 0x0F, "Unknown")

    return {
        "DPCD v.": edp_version,
        "Max Link Rate": link_rate,
        "Max Lane Count": link_count,
    }


class _DefaultIndexAuxPort(AuxPort):
    def __init__(self, kind, index=1, gpu_index=0, *, backend):
        super().__init__(kind, index=index, gpu_index=gpu_index, backend=backend)


class Parade_TC3410(_DefaultIndexAuxPort):
    _PASSWORD = b"PARADE-FW-DP\x00\x06\x03\x03"

    def parse_dpcd(self, read_data: bytes) -> dict:
        return parse_dpcd(read_data)

    def _enable_i2c_over_aux(self, slave_addr: Optional[int] = None) -> None:
        for value in self._PASSWORD:
            self.write_dpcd(0x00480, bytes([value]))
        self.read_dpcd(0x00480, 1)
        self.write_dpcd(0x00482, b"\x80")
        self.write_dpcd(0x0048B, b"\x90")
        if slave_addr is not None:
            self.write_dpcd(0x0048E, bytes([_check_i2c_addr8(slave_addr)+1]))

    def _enable_vcom_i2c_over_aux(self) -> None:
        self._enable_i2c_over_aux()
        self.write_dpcd(0x0048E, b"\x9F")

    def _disable_i2c_over_aux(self) -> None:
        self.write_dpcd(0x00480, b"\x00")
        self.write_dpcd(0x00480, b"\x00")

    def iic_over_aux_write(self, slave_addr: int, reg_addr: int, reg_val: list) -> None:
        self._enable_i2c_over_aux(slave_addr)
        _i2c_write_reg(self, slave_addr, reg_addr, reg_val)
        self._disable_i2c_over_aux()

    def iic_over_aux_read(self, slave_addr: int, reg_addr: int, length: int) -> bytes:
        self._enable_i2c_over_aux(slave_addr)
        result = _i2c_read_reg(self, slave_addr, reg_addr, length)
        self._disable_i2c_over_aux()
        return result

    def write_vcom(self, vcom_addr: int, reg_val: int) -> None:
        self._enable_vcom_i2c_over_aux()
        _i2c_write_byte(self, vcom_addr, reg_val)
        self._disable_i2c_over_aux()

    def read_vcom(self, vcom_addr: int) -> int:
        self._enable_vcom_i2c_over_aux()
        result = _i2c_read_byte(self, vcom_addr)
        self._disable_i2c_over_aux()
        return result

    def tc3410_reg_write(self, tc3410_page: int, tc3410_reg: int, reg_val: int) -> None:
        self.write_dpcd(0x00490, b"\x00")
        for value in b"PARAAUX-REG":
            self.write_dpcd(0x00490, bytes([value]))
        self.read_dpcd(0x00490, 1)
        self.write_dpcd(0x00491, bytes([tc3410_page & 0xFF]))
        self.write_dpcd(0x00492, bytes([tc3410_reg & 0xFF]))
        self.write_dpcd(0x00493, bytes([reg_val & 0xFF]))
        self.write_dpcd(0x00490, b"\x00")

    def tc3410_reg_read(self, tc3410_page: int, tc3410_reg: int) -> bytes:
        self.write_dpcd(0x00490, b"\x00")
        for value in b"PARAAUX-REG":
            self.write_dpcd(0x00490, bytes([value]))
        self.read_dpcd(0x00490, 1)
        self.write_dpcd(0x00491, bytes([tc3410_page & 0xFF]))
        self.write_dpcd(0x00492, bytes([tc3410_reg & 0xFF]))
        result = self.read_dpcd(0x00493, 1)
        self.write_dpcd(0x00490, b"\x00")
        return result

    def change_gamma(self, tc3410_reg: int, reg_val: int) -> None:
        self.tc3410_reg_write(0x04, tc3410_reg, reg_val)
        for reg, value in [
            (0xF0, 0x00),
            (0xF2, 0x00),
            (0xF0, 0x80),
            (0xF0, 0x00),
            (0xF0, 0x01),
            (0xF0, 0x81),
            (0xF0, 0x00),
            (0xF0, 0x82),
            (0xF0, 0x02),
            (0xF0, 0x82),
            (0xF0, 0x00),
        ]:
            self.tc3410_reg_write(0x04, reg, value)


class Nova_NT71877(_DefaultIndexAuxPort):
    def parse_dpcd(self, read_data: bytes) -> dict:
        return parse_dpcd(read_data)

    def _enable_i2c_over_aux(self) -> None:
        self.write_dpcd(0x00102, b"\xC0")
        _i2c_write_reg(self, 0xC0, 0x02, b"\x04\x00")

    def iic_over_aux_write(self, slave_addr: int, reg_addr: int, reg_val: list) -> None:
        self._enable_i2c_over_aux()
        _i2c_write_reg(self, slave_addr, reg_addr, reg_val)

    def iic_over_aux_read(self, slave_addr: int, reg_addr: int, length: int) -> bytes:
        self._enable_i2c_over_aux()
        return _i2c_read_reg(self, slave_addr, reg_addr, length)

    def write_vcom(self, vcom_addr: int, reg_val: int) -> None:
        self._enable_i2c_over_aux()
        _i2c_write_byte(self, vcom_addr, reg_val)

    def read_vcom(self, vcom_addr: int) -> int:
        self._enable_i2c_over_aux()
        return _i2c_read_byte(self, vcom_addr)

    def change_gamma(self, gamma_reg: int, reg_val: int) -> None:
        self._enable_i2c_over_aux()
        _i2c_write_reg(self, 0xC2, 0x34, [gamma_reg, reg_val])

    def write_tcon_reg(self, page: int, reg_addr: int, reg_val: int) -> None:
        self._enable_i2c_over_aux()
        _i2c_write_reg(self, 0xC0, page, [reg_addr, reg_val])

    def read_tcon_reg(self, page: int, reg_addr: int) -> str:
        page = int(page)
        reg_addr = int(reg_addr)
        if not 0 <= page <= 0xFF:
            raise ValueError(f"TCON page must be in range 0x00..0xFF, got 0x{page:X}")
        if not 0 <= reg_addr <= 0xFF:
            raise ValueError(
                f"TCON register offset must be in range 0x00..0xFF, got 0x{reg_addr:X}"
            )

        self._enable_i2c_over_aux()
        aux, port = self._require_open()
        combined_read = getattr(aux, "_ddc", None)
        lock = getattr(aux, "_lock", None)
        if not callable(combined_read) or lock is None:
            raise NotImplementedError(
                "NT71877 TCON reads require combined I2C write/read support"
            )

        # NT71877 reads one complete 256-byte page in a repeated-start
        # transaction. The returned page is indexed directly by reg_addr.
        with lock:
            result = combined_read(port, bytes((0xC2, page, 0x00)), 256)
        return hex(result[reg_addr])


class ANX_ANX2176(_DefaultIndexAuxPort):
    def parse_dpcd(self, read_data: bytes) -> dict:
        return parse_dpcd(read_data)

    def _enable_tcon_access(self) -> None:
        self.write_dpcd(0x004F5, b"\x41\x56\x4F\x20\x16")
        self.write_dpcd(0x004F0, b"\x0E\x00\x00\x00")
        self.write_dpcd(0x004F3, b"\x01")

    def _enable_i2c_over_aux(self) -> None:
        self._enable_tcon_access()
        self.write_dpcd(0x004F0, b"\x0E\x00\x00\x30\x09")

    def iic_over_aux_write(self, slave_addr: int, reg_addr: int, reg_val: list) -> None:
        self._enable_i2c_over_aux()
        _i2c_write_reg(self, slave_addr, reg_addr, reg_val)

    def iic_over_aux_read(self, slave_addr: int, reg_addr: int, length: int) -> bytes:
        self._enable_i2c_over_aux()
        return _i2c_read_reg(self, slave_addr, reg_addr, length)

    def write_vcom(self, vcom_addr: int, reg_val: int) -> None:
        self._enable_i2c_over_aux()
        _i2c_write_byte(self, vcom_addr, reg_val)

    def read_vcom(self, vcom_addr: int) -> int:
        self._enable_i2c_over_aux()
        return _i2c_read_byte(self, vcom_addr)

    def change_gamma(self, gamma_reg: int, reg_val: int) -> None:
        self._enable_tcon_access()
        self.write_dpcd(0x004F0, b"\x0A\x00\x00" + bytes([gamma_reg & 0xFF, reg_val & 0xFF]))

    def get_all_gamma(self):
        pass

    def write_tcon_reg(self, osb: int, offset: int, reg_val: int) -> None:
        b_offset = int(offset).to_bytes(2, "big")
        self._enable_tcon_access()
        self.write_dpcd(0x004F0, bytes([osb & 0xFF, 0x00]) + b_offset + bytes([reg_val & 0xFF]))

    def read_tcon_reg(self, osb: int, offset: int, length: int) -> int:
        b_offset = int(offset).to_bytes(2, "big")
        self._enable_tcon_access()
        self.write_dpcd(0x004F0, bytes([osb & 0xFF, 0x00]) + b_offset)
        return int.from_bytes(self.read_dpcd(0x004F4, length), byteorder="big")
