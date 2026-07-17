# v1.6 默认不跳过全 FF 页：顺序 Page Program 整个 Bin，保留 v1.5 GD25Q40C 兼容处理与 checksum 显示
# 说明：需要把 jtool.dll 放在本文件同目录，或当前工作目录下。

from ctypes import (
    cdll, c_void_p,
    c_uint8, c_uint16, c_uint32,
    c_char_p, c_int,
    POINTER, CFUNCTYPE, byref
)

from enum import IntEnum
import ctypes
import os
import time
import re
import hashlib
import zlib
from typing import Iterable, Optional, Union, Callable


# -----------------------------------------------------------------------------
# DLL 加载
# -----------------------------------------------------------------------------
_DLL_DIR = os.path.dirname(os.path.abspath(__file__))
_DLL_PATH = os.path.join(_DLL_DIR, "jtool.dll")
if not os.path.exists(_DLL_PATH):
    _DLL_PATH = "./jtool.dll"

# 原库使用 cdll.LoadLibrary，这里保持不变，兼容旧代码。
jtool = cdll.LoadLibrary(_DLL_PATH)


# -----------------------------------------------------------------------------
# 枚举定义，与 jtool.h 保持一致
# -----------------------------------------------------------------------------
class DevTypeEnum(IntEnum):
    dev_all = -1
    dev_i2c = 0
    dev_io = 1
    dev_spi = 2
    dev_can = 3
    dev_max = 4


class ErrorType(IntEnum):
    ErrNone       = 0           # 成功
    ErrParam      = 1 << 0      # 参数错误
    ErrDisconnect = 1 << 1      # USB 断开
    ErrBusy       = 1 << 2      # USB 发送忙
    ErrWaiting    = 1 << 3      # 正在等待回复
    ErrTimeOut    = 1 << 4      # 通信超时
    ErrDataParse  = 1 << 5      # 通信数据错误
    ErrFailACK    = 1 << 6      # 返回失败参数


class REGADDR_TYPE(IntEnum):
    REGADDR_NONE  = 0  # 不发送地址
    REGADDR_8Bit  = 1  # 发送 8 位地址
    REGADDR_16Bit = 2  # 发送 16 位地址
    REGADDR_24Bit = 3  # 发送 24 位地址
    REGADDR_32Bit = 4  # 发送 32 位地址


class QSPI_TYPE(IntEnum):
    SINGLEALL = 0  # 所有阶段都是单线
    QUADALL   = 1  # 所有阶段都是四线
    QUADDATA  = 2  # 仅数据阶段四线，其他单线
    SINGLECMD = 3  # 仅指令阶段单线，其他四线


class SPICK_TYPE(IntEnum):
    LOW_1EDG   = 0  # CPOL=0, CPHA=0，常见 SPI Mode 0
    LOW_2EDG   = 1  # CPOL=0, CPHA=1，常见 SPI Mode 1
    HIGH_1EDG  = 2  # CPOL=1, CPHA=0，常见 SPI Mode 2
    HIGH_2EDG  = 3  # CPOL=1, CPHA=1，常见 SPI Mode 3


class SPIFIRSTBIT_TYPE(IntEnum):
    ENDIAN_MSB = 0  # 高位在前
    ENDIAN_LSB = 1  # 低位在前


class FIELDLEN_TYPE(IntEnum):
    FIELD_NONE  = 0  # 无
    FIELD_ONE   = 1  # 1 字节
    FIELD_TWO   = 2  # 2 字节
    FIELD_THREE = 3  # 3 字节
    FIELD_FOUR  = 4  # 4 字节


class INT_TYPE_ENUM(IntEnum):
    INT_NONE       = 0  # 无
    INT_RISE       = 1  # 上升沿
    INT_FALL       = 2  # 下降沿
    INT_HIGH       = 3  # 高电平
    INT_LOW        = 4  # 低电平
    INT_RISE_FALL  = 5  # 双边沿


# 兼容旧代码：旧版本中最后把 INT_TYPE 覆盖成 c_int，这里也提供同名别名。
INT_TYPE = c_int

# 回调函数类型
I2CIntCallbackFun = CFUNCTYPE(None)
SPIIntCallbackFun = CFUNCTYPE(None)


# 兼容旧代码中使用的常量
DEV_ALL = int(DevTypeEnum.dev_all)
DEV_I2C = int(DevTypeEnum.dev_i2c)
DEV_IO  = int(DevTypeEnum.dev_io)
DEV_SPI = int(DevTypeEnum.dev_spi)
DEV_CAN = int(DevTypeEnum.dev_can)


# -----------------------------------------------------------------------------
# ctypes 函数原型
# -----------------------------------------------------------------------------
def _set_prototypes():
    # 设备操作 API
    jtool.DevicesScan.argtypes = [c_int, POINTER(c_int)]
    jtool.DevicesScan.restype  = c_char_p

    jtool.DevOpen.argtypes = [c_int, c_char_p, c_int]
    jtool.DevOpen.restype  = c_void_p

    jtool.DevClose.argtypes = [c_void_p]
    jtool.DevClose.restype  = c_int

    # JI2C API
    jtool.I2CScan.argtypes  = [c_void_p, POINTER(c_uint8), POINTER(c_uint8)]
    jtool.I2CScan.restype   = c_int

    jtool.I2CWrite.argtypes = [c_void_p, c_uint8, c_int, c_uint32, c_uint16, POINTER(c_uint8)]
    jtool.I2CWrite.restype  = c_int

    jtool.I2CRead.argtypes  = [c_void_p, c_uint8, c_int, c_uint32, c_uint16, POINTER(c_uint8)]
    jtool.I2CRead.restype   = c_int

    jtool.I2CReadWithDelay.argtypes = [
        c_void_p, c_uint8, c_int, c_uint32, c_uint16, POINTER(c_uint8), c_uint8, c_uint8
    ]
    jtool.I2CReadWithDelay.restype = c_int

    jtool.EEWrite.argtypes = [c_void_p, c_uint8, c_int, c_uint16, c_uint32, c_uint32, POINTER(c_uint8)]
    jtool.EEWrite.restype  = c_int

    jtool.EERead.argtypes  = [c_void_p, c_uint8, c_int, c_uint32, c_uint32, POINTER(c_uint8)]
    jtool.EERead.restype   = c_int

    jtool.I2CRegisterIntCallback.argtypes = [c_void_p, c_int, I2CIntCallbackFun]
    jtool.I2CRegisterIntCallback.restype  = c_int

    jtool.I2CCloseIntCallback.argtypes = [c_void_p]
    jtool.I2CCloseIntCallback.restype  = c_int

    jtool.JI2CReboot.argtypes = [c_void_p]
    jtool.JI2CReboot.restype  = c_int

    jtool.JI2CSetVcc.argtypes = [c_void_p, c_uint8]
    jtool.JI2CSetVcc.restype  = c_int

    jtool.JI2CSetVio.argtypes = [c_void_p, c_uint8]
    jtool.JI2CSetVio.restype  = c_int

    jtool.JI2CSetSpeed.argtypes = [c_void_p, c_uint8]
    jtool.JI2CSetSpeed.restype  = c_int

    jtool.JI2CSetHardVersion.argtypes = [c_void_p, c_char_p]
    jtool.JI2CSetHardVersion.restype  = c_int

    jtool.JI2CSetID.argtypes = [c_void_p, c_uint16]
    jtool.JI2CSetID.restype  = c_int

    jtool.JI2CIntoBoot.argtypes = [c_void_p]
    jtool.JI2CIntoBoot.restype  = c_int

    # JSPI API
    jtool.SPIWriteOnly.argtypes = [c_void_p, c_int, c_int, c_uint32, POINTER(c_uint8)]
    jtool.SPIWriteOnly.restype  = c_int

    jtool.SPIReadOnly.argtypes  = [c_void_p, c_int, c_int, c_uint32, POINTER(c_uint8)]
    jtool.SPIReadOnly.restype   = c_int

    jtool.SPIWriteRead.argtypes = [c_void_p, c_int, c_int, c_uint32, POINTER(c_uint8), POINTER(c_uint8)]
    jtool.SPIWriteRead.restype  = c_int

    jtool.QSPIWriteOnly.argtypes = [c_void_p, c_int, c_int, c_uint32, POINTER(c_uint8)]
    jtool.QSPIWriteOnly.restype  = c_int

    jtool.QSPIReadOnly.argtypes  = [c_void_p, c_int, c_int, c_uint32, POINTER(c_uint8)]
    jtool.QSPIReadOnly.restype   = c_int

    jtool.SPIWriteWithCMD.argtypes = [
        c_void_p, c_int, c_int,
        c_int, c_int, c_uint32,
        c_int, c_uint32,
        c_int, c_uint32,
        c_int, c_uint32,
        POINTER(c_uint8)
    ]
    jtool.SPIWriteWithCMD.restype = c_int

    jtool.SPIReadWithCMD.argtypes = [
        c_void_p, c_int, c_int,
        c_int, c_int, c_uint32,
        c_int, c_uint32,
        c_int, c_uint32,
        c_int, c_uint32,
        POINTER(c_uint8)
    ]
    jtool.SPIReadWithCMD.restype = c_int

    jtool.SPIRegisterIntCallback.argtypes = [c_void_p, c_int, SPIIntCallbackFun]
    jtool.SPIRegisterIntCallback.restype  = c_int

    jtool.SPICloseIntCallback.argtypes = [c_void_p]
    jtool.SPICloseIntCallback.restype  = c_int

    jtool.JSPIReboot.argtypes = [c_void_p]
    jtool.JSPIReboot.restype  = c_int

    jtool.JSPISetVcc.argtypes = [c_void_p, c_uint8]
    jtool.JSPISetVcc.restype  = c_int

    jtool.JSPISetVio.argtypes = [c_void_p, c_uint8]
    jtool.JSPISetVio.restype  = c_int

    jtool.JSPISetSpeed.argtypes = [c_void_p, c_uint8]
    jtool.JSPISetSpeed.restype  = c_int

    jtool.JSPISetHardVersion.argtypes = [c_void_p, c_char_p]
    jtool.JSPISetHardVersion.restype  = c_int

    jtool.JSPISetID.argtypes = [c_void_p, c_uint16]
    jtool.JSPISetID.restype  = c_int

    jtool.JSPIIntoBoot.argtypes = [c_void_p]
    jtool.JSPIIntoBoot.restype  = c_int


_set_prototypes()


# -----------------------------------------------------------------------------
# 通用工具函数
# -----------------------------------------------------------------------------
def _error_name(err: int) -> str:
    try:
        return ErrorType(int(err)).name
    except ValueError:
        names = [e.name for e in ErrorType if int(err) & int(e)]
        return "|".join(names) if names else f"UnknownError({err})"


def _check_err(err: int, func_name: str = "JTool API") -> None:
    err = int(err)
    if err != 0:
        raise RuntimeError(f"{func_name} 失败，错误码：{err} ({_error_name(err)})")


def _to_u8_list(data: Union[bytes, bytearray, Iterable[int]]) -> list[int]:
    if isinstance(data, (bytes, bytearray)):
        data_list = list(data)
    else:
        data_list = list(data)
    for i, v in enumerate(data_list):
        if not 0 <= int(v) <= 0xFF:
            raise ValueError(f"data[{i}]={v!r} 超出 uint8 范围")
    return [int(v) for v in data_list]


def _make_buf(data: Union[bytes, bytearray, Iterable[int], None]):
    if data is None:
        return None, 0
    data_list = _to_u8_list(data)
    length = len(data_list)
    if length == 0:
        return None, 0
    return (c_uint8 * length)(*data_list), length


def _make_empty_buf(length: int):
    if length < 0:
        raise ValueError("length 不能小于 0")
    if length == 0:
        return None
    return (c_uint8 * length)()


def _field_len(value: Union[FIELDLEN_TYPE, int, None]) -> FIELDLEN_TYPE:
    if value is None:
        return FIELDLEN_TYPE.FIELD_NONE
    if isinstance(value, FIELDLEN_TYPE):
        return value
    try:
        return FIELDLEN_TYPE(int(value))
    except ValueError as exc:
        raise ValueError("字段长度只能是 0/1/2/3/4 或 FIELDLEN_TYPE") from exc


def _field_to_bytes(value: Optional[int], field_len: Union[FIELDLEN_TYPE, int, None]) -> list[int]:
    """按 SPI NOR 常用格式把 cmd/addr/alt 字段转成 MSB-first 字节序。"""
    flen = int(_field_len(field_len))
    if flen == 0:
        return []
    v = 0 if value is None else int(value)
    if v < 0 or v >= (1 << (8 * flen)):
        raise ValueError(f"字段值 0x{v:X} 超出 {flen} 字节范围")
    return [(v >> (8 * i)) & 0xFF for i in range(flen - 1, -1, -1)]


def _pack_spi_single_cmd(
    cmd: Optional[int],
    cmd_len: Union[FIELDLEN_TYPE, int, None],
    addr: Optional[int],
    addr_len: Union[FIELDLEN_TYPE, int, None],
    alt: Optional[int],
    alt_len: Union[FIELDLEN_TYPE, int, None],
    dummy_len: Union[FIELDLEN_TYPE, int, None],
    data: Union[bytes, bytearray, Iterable[int], None] = None,
) -> list[int]:
    """把 SINGLEALL 的 CMD/ADDR/ALT/DUMMY/DATA 打包成可由 SPIWriteOnly/SPIWriteRead 发送的原始字节。"""
    out: list[int] = []
    out += _field_to_bytes(cmd, cmd_len)
    out += _field_to_bytes(addr, addr_len)
    out += _field_to_bytes(alt, alt_len)
    out += [0x00] * int(_field_len(dummy_len))
    if data is not None:
        out += _to_u8_list(data)
    return out



def bytes_to_hex(data: Iterable[int], sep: str = " ") -> str:
    return sep.join(f"{int(x) & 0xFF:02X}" for x in data)


# -----------------------------------------------------------------------------
# 校验和 / 摘要显示工具
# -----------------------------------------------------------------------------
def human_size(n: int) -> str:
    """把字节数格式化为易读字符串。"""
    n = int(n)
    units = ["B", "KB", "MB", "GB"]
    value = float(n)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{n} B"
            return f"{value:.2f} {unit}"
        value /= 1024


class ChecksumContext:
    """增量计算 length / CRC32 / SUM32 / SHA256。"""
    def __init__(self):
        self.length = 0
        self.crc32 = 0
        self.sum32 = 0
        self._sha256 = hashlib.sha256()

    def update(self, data: Union[bytes, bytearray, Iterable[int]]) -> None:
        if isinstance(data, bytes):
            b = data
        elif isinstance(data, bytearray):
            b = bytes(data)
        else:
            b = bytes(_to_u8_list(data))
        self.length += len(b)
        self.crc32 = zlib.crc32(b, self.crc32) & 0xFFFFFFFF
        self.sum32 = (self.sum32 + sum(b)) & 0xFFFFFFFF
        self._sha256.update(b)

    def digest(self) -> dict:
        return {
            "length": self.length,
            "crc32": self.crc32 & 0xFFFFFFFF,
            "sum32": self.sum32 & 0xFFFFFFFF,
            "sha256": self._sha256.hexdigest(),
        }


def checksum_bytes(data: Union[bytes, bytearray, Iterable[int]]) -> dict:
    ctx = ChecksumContext()
    ctx.update(data)
    return ctx.digest()


def checksum_file(file_path: str, chunk_size: int = 1024 * 1024) -> dict:
    """计算文件校验和，不访问硬件。"""
    ctx = ChecksumContext()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            ctx.update(chunk)
    return ctx.digest()


def format_checksum(info: dict, include_sha256: bool = True) -> str:
    """把 checksum dict 格式化为单行字符串。"""
    s = (
        f"size={info['length']} ({human_size(info['length'])}), "
        f"CRC32=0x{info['crc32']:08X}, "
        f"SUM32=0x{info['sum32']:08X}"
    )
    if include_sha256:
        s += f", SHA256={info['sha256']}"
    return s


def print_checksum(title: str, info: dict, include_sha256: bool = True) -> None:
    print(f"{title}: {format_checksum(info, include_sha256=include_sha256)}")


def make_console_progress(prefix: str = "progress", min_interval_s: float = 0.2):
    """
    生成进度回调：progress(done, total)。
    用于 flash_program_file / flash_read_to_file / verify_flash_file。
    """
    state = {"last_t": 0.0, "last_done": -1}

    def _progress(done: int, total: int):
        now = time.time()
        done = int(done)
        total = int(total)
        if total <= 0:
            return
        if done != total and now - state["last_t"] < min_interval_s and done != 0:
            return
        state["last_t"] = now
        state["last_done"] = done
        pct = done * 100.0 / total
        print(f"\r{prefix}: {done}/{total} ({pct:.1f}%)", end="", flush=True)
        if done >= total:
            print()

    return _progress


# -----------------------------------------------------------------------------
# 设备打开/关闭：保留旧 open_device，同时增加 SPI 打开函数
# -----------------------------------------------------------------------------
def scan_devices_sn(dev_type: Union[int, DevTypeEnum] = DevTypeEnum.dev_all) -> list[str]:
    """扫描设备并返回 SN 列表。默认扫描所有类型，兼容旧行为。"""
    cnt = c_int()
    raw = jtool.DevicesScan(c_int(int(dev_type)), byref(cnt))
    text = raw.decode("utf-8", errors="ignore") if raw else ""
    lines = text.split("\r\n")

    sn_list = []
    for line in lines:
        m = re.search(r"SN:([0-9A-Za-z]+)", line)
        if m:
            sn_list.append(m.group(1))
    return sn_list


def scan_devices_raw(dev_type: Union[int, DevTypeEnum] = DevTypeEnum.dev_all) -> str:
    """返回 DevicesScan 的原始文本，便于调试设备类型和 ID。"""
    cnt = c_int()
    raw = jtool.DevicesScan(c_int(int(dev_type)), byref(cnt))
    return raw.decode("utf-8", errors="ignore") if raw else ""


def open_device(sn: str = None, idx: int = -1,
                dev_type: Union[int, DevTypeEnum] = DevTypeEnum.dev_i2c):
    """
    打开设备。

    兼容旧代码：open_device(sn, idx) 默认仍然打开 I2C 设备。
    新增用法：open_device(sn, dev_type=DevTypeEnum.dev_spi) 打开 SPI 设备。
    """
    sn_bytes = sn.encode("ascii") if sn else None
    handle = jtool.DevOpen(c_int(int(dev_type)), sn_bytes, c_int(idx))
    if not handle:
        raise RuntimeError(f"打开设备失败：dev_type={int(dev_type)}, sn={sn}, idx={idx}")
    return handle


def close_device(handle) -> None:
    if handle:
        ok = jtool.DevClose(handle)
        if not ok:
            raise RuntimeError("DevClose 失败")


# -----------------------------------------------------------------------------
# I2C 旧接口：保持函数名和参数行为
# -----------------------------------------------------------------------------
def i2c_write(handle, addr, reg, data):
    """向 I2C 从机 8-bit reg 地址写入数据，兼容旧函数。"""
    buf, length = _make_buf(data)
    if length == 0:
        raise ValueError("data 不能为空")

    err = jtool.I2CWrite(
        handle,
        c_uint8(addr),
        c_int(REGADDR_TYPE.REGADDR_8Bit),
        c_uint32(reg),
        c_uint16(length),
        buf
    )
    _check_err(err, "I2CWrite")


def i2c_write_no_reg(handle, addr, data):
    """向 I2C 从机不发送寄存器地址直接写入数据，兼容旧函数。"""
    buf, length = _make_buf(data)
    if length == 0:
        raise ValueError("data 不能为空")

    err = jtool.I2CWrite(
        handle,
        c_uint8(addr),
        c_int(REGADDR_TYPE.REGADDR_NONE),
        c_uint32(0),
        c_uint16(length),
        buf
    )
    _check_err(err, "I2CWrite(no_reg)")


def i2c_read(handle, addr, reg, length=1):
    """从 I2C 从机 8-bit reg 地址读取数据，兼容旧函数。"""
    if length <= 0:
        raise ValueError("length 必须大于 0")
    buf = _make_empty_buf(length)
    err = jtool.I2CRead(
        handle,
        c_uint8(addr),
        c_int(REGADDR_TYPE.REGADDR_8Bit),
        c_uint32(reg),
        c_uint16(length),
        buf
    )
    _check_err(err, "I2CRead")
    return [buf[i] for i in range(length)]


def i2c_read_no_reg(handle, addr, length=1):
    """从 I2C 从机不发送寄存器地址直接读取数据。"""
    if length <= 0:
        raise ValueError("length 必须大于 0")
    buf = _make_empty_buf(length)
    err = jtool.I2CRead(
        handle,
        c_uint8(addr),
        c_int(REGADDR_TYPE.REGADDR_NONE),
        c_uint32(0),
        c_uint16(length),
        buf
    )
    _check_err(err, "I2CRead(no_reg)")
    return [buf[i] for i in range(length)]


def i2c_scan(handle) -> list[int]:
    cnt = c_uint8()
    result = (c_uint8 * 128)()
    err = jtool.I2CScan(handle, byref(cnt), result)
    _check_err(err, "I2CScan")
    return [result[i] for i in range(int(cnt.value))]


# -----------------------------------------------------------------------------
# JSPI 参数设置封装
# 注意：val 的具体档位由 JTool 固件/软件定义，这里只封装 DLL 调用。
# -----------------------------------------------------------------------------
def jspi_set_vcc(handle, val: int) -> None:
    err = jtool.JSPISetVcc(handle, c_uint8(val))
    _check_err(err, "JSPISetVcc")


def jspi_set_vio(handle, val: int) -> None:
    err = jtool.JSPISetVio(handle, c_uint8(val))
    _check_err(err, "JSPISetVio")


def jspi_set_speed(handle, val: int) -> None:
    err = jtool.JSPISetSpeed(handle, c_uint8(val))
    _check_err(err, "JSPISetSpeed")


def jspi_reboot(handle) -> None:
    err = jtool.JSPIReboot(handle)
    _check_err(err, "JSPIReboot")


# -----------------------------------------------------------------------------
# SPI/QSPI 原始收发接口
# -----------------------------------------------------------------------------
def spi_write_only(handle, data: Union[bytes, bytearray, Iterable[int]],
                   ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
                   firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB) -> None:
    """SPI 只写：整个事务按 data 长度输出。"""
    buf, length = _make_buf(data)
    if length == 0:
        raise ValueError("data 不能为空")
    err = jtool.SPIWriteOnly(handle, c_int(int(ck)), c_int(int(firstbit)), c_uint32(length), buf)
    _check_err(err, "SPIWriteOnly")


def spi_read_only(handle, length: int,
                  ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
                  firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB) -> list[int]:
    """SPI 只读：仅产生 clock 并读取数据。通常不适合直接读 SPI NOR 命令。"""
    if length <= 0:
        raise ValueError("length 必须大于 0")
    buf = _make_empty_buf(length)
    err = jtool.SPIReadOnly(handle, c_int(int(ck)), c_int(int(firstbit)), c_uint32(length), buf)
    _check_err(err, "SPIReadOnly")
    return [buf[i] for i in range(length)]


def spi_write_read(handle, data: Union[bytes, bytearray, Iterable[int]],
                   ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
                   firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB) -> list[int]:
    """
    SPI 同步写读，全双工长度相同。
    例如 raw 读 JEDEC ID 可发送 [0x9F, 0x00, 0x00, 0x00]，返回值通常第 1 字节无效，后 3 字节为 ID。
    """
    data_buf, length = _make_buf(data)
    if length == 0:
        raise ValueError("data 不能为空")
    read_buf = _make_empty_buf(length)
    err = jtool.SPIWriteRead(handle, c_int(int(ck)), c_int(int(firstbit)), c_uint32(length), data_buf, read_buf)
    _check_err(err, "SPIWriteRead")
    return [read_buf[i] for i in range(length)]


def qspi_write_only(handle, data: Union[bytes, bytearray, Iterable[int]],
                    ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
                    firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB) -> None:
    buf, length = _make_buf(data)
    if length == 0:
        raise ValueError("data 不能为空")
    err = jtool.QSPIWriteOnly(handle, c_int(int(ck)), c_int(int(firstbit)), c_uint32(length), buf)
    _check_err(err, "QSPIWriteOnly")


def qspi_read_only(handle, length: int,
                   ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
                   firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB) -> list[int]:
    if length <= 0:
        raise ValueError("length 必须大于 0")
    buf = _make_empty_buf(length)
    err = jtool.QSPIReadOnly(handle, c_int(int(ck)), c_int(int(firstbit)), c_uint32(length), buf)
    _check_err(err, "QSPIReadOnly")
    return [buf[i] for i in range(length)]


# -----------------------------------------------------------------------------
# 带 CMD/ADDR/ALT/DUMMY 的 SPI Flash 风格接口
# -----------------------------------------------------------------------------
def spi_write_with_cmd(
    handle,
    cmd: Optional[int] = None,
    data: Union[bytes, bytearray, Iterable[int], None] = None,
    addr: Optional[int] = None,
    alt: Optional[int] = None,
    dummy_len: Union[FIELDLEN_TYPE, int, None] = FIELDLEN_TYPE.FIELD_NONE,
    cmd_len: Union[FIELDLEN_TYPE, int, None] = None,
    addr_len: Union[FIELDLEN_TYPE, int, None] = None,
    alt_len: Union[FIELDLEN_TYPE, int, None] = None,
    qspi_type: QSPI_TYPE = QSPI_TYPE.SINGLEALL,
    ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
    firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB,
) -> None:
    """
    SPI 写命令封装。

    v1.3 变更：对 SINGLEALL 普通 SPI，优先用 SPIWriteOnly 发送完整原始字节流，
    避免某些 JTool 固件/GUI DLL 在 len=0 的 SPIWriteWithCMD 调用上返回 ErrParam。

    常见示例：
      spi_write_with_cmd(h, cmd=0x06)                              # WREN -> 发送 06
      spi_write_with_cmd(h, cmd=0xC7)                              # Chip Erase -> 发送 C7
      spi_write_with_cmd(h, cmd=0x20, addr=0x001000)               # Sector Erase -> 发送 20 00 10 00
      spi_write_with_cmd(h, cmd=0x02, addr=0x000000, data=b'...')  # Page Program
    """
    if cmd_len is None:
        cmd_len = FIELDLEN_TYPE.FIELD_ONE if cmd is not None else FIELDLEN_TYPE.FIELD_NONE
    if addr_len is None:
        addr_len = FIELDLEN_TYPE.FIELD_THREE if addr is not None else FIELDLEN_TYPE.FIELD_NONE
    if alt_len is None:
        alt_len = FIELDLEN_TYPE.FIELD_ONE if alt is not None else FIELDLEN_TYPE.FIELD_NONE

    # 普通单线 SPI NOR 命令全部可打包为一个连续字节流。
    # 这能覆盖 WREN/WRDI/CE/SE/PP/WRSR，并避免 SPIWriteWithCMD 对 len=0 不兼容。
    if int(qspi_type) == int(QSPI_TYPE.SINGLEALL):
        raw = _pack_spi_single_cmd(cmd, cmd_len, addr, addr_len, alt, alt_len, dummy_len, data)
        if not raw:
            raise ValueError("SPI 写入内容为空：cmd/addr/alt/dummy/data 至少需要一个字段")
        spi_write_only(handle, raw, ck=ck, firstbit=firstbit)
        return

    # 非 SINGLEALL，例如 Quad 命令，仍走 DLL 的 WithCMD 接口。
    data_buf, length = _make_buf(data)
    err = jtool.SPIWriteWithCMD(
        handle,
        c_int(int(ck)),
        c_int(int(firstbit)),
        c_int(int(qspi_type)),
        c_int(int(_field_len(cmd_len))),
        c_uint32(0 if cmd is None else int(cmd)),
        c_int(int(_field_len(addr_len))),
        c_uint32(0 if addr is None else int(addr)),
        c_int(int(_field_len(alt_len))),
        c_uint32(0 if alt is None else int(alt)),
        c_int(int(_field_len(dummy_len))),
        c_uint32(length),
        data_buf
    )
    _check_err(err, "SPIWriteWithCMD")


def spi_read_with_cmd(
    handle,
    cmd: Optional[int] = None,
    length: int = 1,
    addr: Optional[int] = None,
    alt: Optional[int] = None,
    dummy_len: Union[FIELDLEN_TYPE, int, None] = FIELDLEN_TYPE.FIELD_NONE,
    cmd_len: Union[FIELDLEN_TYPE, int, None] = None,
    addr_len: Union[FIELDLEN_TYPE, int, None] = None,
    alt_len: Union[FIELDLEN_TYPE, int, None] = None,
    qspi_type: QSPI_TYPE = QSPI_TYPE.SINGLEALL,
    ck: SPICK_TYPE = SPICK_TYPE.LOW_1EDG,
    firstbit: SPIFIRSTBIT_TYPE = SPIFIRSTBIT_TYPE.ENDIAN_MSB,
) -> list[int]:
    """
    SPI 读命令封装。

    对 SINGLEALL 普通 SPI，优先用 SPIReadWithCMD；如果 DLL 返回 ErrParam，
    自动退回到 SPIWriteRead 原始全双工方式：发送 CMD/ADDR/DUMMY + 若干 0x00，
    返回最后 length 个字节。
    """
    if length <= 0:
        raise ValueError("length 必须大于 0")
    if cmd_len is None:
        cmd_len = FIELDLEN_TYPE.FIELD_ONE if cmd is not None else FIELDLEN_TYPE.FIELD_NONE
    if addr_len is None:
        addr_len = FIELDLEN_TYPE.FIELD_THREE if addr is not None else FIELDLEN_TYPE.FIELD_NONE
    if alt_len is None:
        alt_len = FIELDLEN_TYPE.FIELD_ONE if alt is not None else FIELDLEN_TYPE.FIELD_NONE

    read_buf = _make_empty_buf(length)
    err = jtool.SPIReadWithCMD(
        handle,
        c_int(int(ck)),
        c_int(int(firstbit)),
        c_int(int(qspi_type)),
        c_int(int(_field_len(cmd_len))),
        c_uint32(0 if cmd is None else int(cmd)),
        c_int(int(_field_len(addr_len))),
        c_uint32(0 if addr is None else int(addr)),
        c_int(int(_field_len(alt_len))),
        c_uint32(0 if alt is None else int(alt)),
        c_int(int(_field_len(dummy_len))),
        c_uint32(length),
        read_buf
    )
    if int(err) == 0:
        return [read_buf[i] for i in range(length)]

    # 对普通单线 SPI 提供 fallback。QSPI 的时序无法用 SPIWriteRead 等价模拟。
    if int(qspi_type) == int(QSPI_TYPE.SINGLEALL) and int(err) == int(ErrorType.ErrParam):
        prefix = _pack_spi_single_cmd(cmd, cmd_len, addr, addr_len, alt, alt_len, dummy_len, None)
        raw_tx = prefix + [0x00] * length
        raw_rx = spi_write_read(handle, raw_tx, ck=ck, firstbit=firstbit)
        return raw_rx[-length:]

    _check_err(err, "SPIReadWithCMD")
    raise RuntimeError("unreachable")


# -----------------------------------------------------------------------------
# SPI NOR Flash 常用操作，默认适配 MX25V4035F 这类 24-bit 地址 SPI NOR
# -----------------------------------------------------------------------------
FLASH_CMD_WREN       = 0x06
FLASH_CMD_WRDI       = 0x04
FLASH_CMD_RDSR       = 0x05      # GD/MX: Status Register low byte / S7~S0
FLASH_CMD_RDSR2      = 0x35      # GD25Q40C: Status Register high byte / S15~S8
FLASH_CMD_WRSR       = 0x01
FLASH_CMD_VOL_WREN   = 0x50      # GD25Q40C: Write Enable for Volatile Status Register
FLASH_CMD_READ       = 0x03
FLASH_CMD_FAST_READ  = 0x0B
FLASH_CMD_PP         = 0x02
FLASH_CMD_QPP_GD     = 0x32      # GD25Q40C Quad Page Program
FLASH_CMD_QPP_MX     = 0x38      # MX25V4035F 4 x I/O Page Program
FLASH_CMD_SE_4K      = 0x20
FLASH_CMD_BE_32K     = 0x52
FLASH_CMD_BE_64K     = 0xD8
FLASH_CMD_CE         = 0xC7
FLASH_CMD_CE_ALT     = 0x60
FLASH_CMD_RDID       = 0x9F
FLASH_CMD_REMS       = 0x90
FLASH_CMD_RES        = 0xAB
FLASH_CMD_RESET_EN   = 0x66
FLASH_CMD_RESET      = 0x99
FLASH_CMD_CRMR       = 0xFF      # GD25Q40C Continuous Read Mode Reset


SUPPORTED_FLASH = {
    (0xC2, 0x23, 0x13): {
        "name": "Macronix MX25V4035F",
        "vendor": "Macronix",
        "size": 512 * 1024,
        "page_size": 256,
        "sector_size": 4096,
        "qpp_cmd": FLASH_CMD_QPP_MX,
        "status_layout": "mx25v4035f",
    },
    (0xC8, 0x40, 0x13): {
        "name": "GigaDevice GD25Q40C",
        "vendor": "GigaDevice",
        "size": 512 * 1024,
        "page_size": 256,
        "sector_size": 4096,
        "qpp_cmd": FLASH_CMD_QPP_GD,
        "status_layout": "gd25q40c",
    },
}


def flash_read_id(handle) -> list[int]:
    """读取 JEDEC ID。MX25V4035F=[C2 23 13]；GD25Q40C=[C8 40 13]。"""
    return spi_read_with_cmd(handle, cmd=FLASH_CMD_RDID, length=3)


def flash_get_profile(handle, strict: bool = False) -> dict:
    """读取 JEDEC ID 并返回芯片 profile；strict=True 时未知 ID 直接报错。"""
    jedec = tuple(flash_read_id(handle))
    profile = SUPPORTED_FLASH.get(jedec)
    if profile is None:
        if strict:
            raise RuntimeError(f"未知 SPI NOR JEDEC ID: {bytes_to_hex(jedec)}")
        return {
            "name": f"Unknown SPI NOR ({bytes_to_hex(jedec)})",
            "vendor": "Unknown",
            "size": None,
            "page_size": 256,
            "sector_size": 4096,
            "qpp_cmd": None,
            "status_layout": "generic",
            "jedec_id": jedec,
        }
    out = dict(profile)
    out["jedec_id"] = jedec
    return out


def flash_print_info(handle) -> dict:
    """打印并返回当前 Flash 芯片信息。"""
    profile = flash_get_profile(handle, strict=False)
    size = profile.get("size")
    size_s = human_size(size) if isinstance(size, int) else "unknown"
    print(f"JEDEC ID: {bytes_to_hex(profile['jedec_id'])}")
    print(f"Flash: {profile['name']}, size={size_s}, page={profile.get('page_size')}B, sector={profile.get('sector_size')}B")
    return profile


def flash_read_status(handle) -> int:
    """读取状态寄存器低字节。GD25Q40C/MX25V4035F: bit0=WIP, bit1=WEL。"""
    return spi_read_with_cmd(handle, cmd=FLASH_CMD_RDSR, length=1)[0]


def flash_read_status2(handle) -> int:
    """读取 GD25Q40C 状态寄存器高字节 S15~S8；其他芯片未必支持该命令。"""
    return spi_read_with_cmd(handle, cmd=FLASH_CMD_RDSR2, length=1)[0]


def flash_read_status16(handle) -> int:
    """读取 16-bit 状态寄存器。低字节来自 05h，高字节来自 35h。"""
    sr1 = flash_read_status(handle)
    sr2 = flash_read_status2(handle)
    return sr1 | (sr2 << 8)


def flash_write_enable(handle) -> None:
    spi_write_with_cmd(handle, cmd=FLASH_CMD_WREN)


def flash_write_disable(handle) -> None:
    spi_write_with_cmd(handle, cmd=FLASH_CMD_WRDI)


def flash_wait_ready(handle, timeout_s: float = 10.0, interval_s: float = 0.01) -> int:
    """轮询 SR.WIP，直到 Flash 空闲，返回最终 SR 低字节。"""
    t0 = time.time()
    while True:
        sr = flash_read_status(handle)
        if (sr & 0x01) == 0:
            return sr
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"等待 Flash WIP=0 超时，最后 SR=0x{sr:02X}")
        time.sleep(interval_s)


def flash_write_status(handle, status: int, config: Optional[int] = None,
                       timeout_s: float = 2.0) -> None:
    """写状态寄存器。config 不为 None 时发送两个字节：S7~S0, S15~S8。"""
    data = [status & 0xFF] if config is None else [status & 0xFF, config & 0xFF]
    flash_write_enable(handle)
    spi_write_with_cmd(handle, cmd=FLASH_CMD_WRSR, data=data)
    flash_wait_ready(handle, timeout_s=timeout_s)


def gd25q40c_clear_block_protection(handle, preserve_qe: bool = False, timeout_s: float = 2.0) -> tuple[int, int]:
    """
    GD25Q40C 清保护：
      SR1/S7~S0:  bit7=SRP0, bit6..2=BP4..BP0, bit1=WEL, bit0=WIP
      SR2/S15~S8: bit14=CMP, bit9=QE, bit8=SRP1
    为保证 Chip Erase 可执行，需要 BP2..BP0=0 且 CMP=0；这里同时清 BP4..BP0、SRP0、SRP1、CMP。
    preserve_qe=False 时同时清 QE，适合普通单线 SPI，避免 WP#/HOLD# 被当作 IO2/IO3。
    """
    sr1 = flash_read_status(handle)
    sr2 = flash_read_status2(handle)
    new_sr1 = 0x00
    new_sr2 = (sr2 & 0x02) if preserve_qe else 0x00  # 只可选保留 QE(S9)
    if sr1 != new_sr1 or (sr2 & 0x43) != new_sr2:  # bit6 CMP, bit1 QE, bit0 SRP1
        flash_write_status(handle, new_sr1, new_sr2, timeout_s=timeout_s)
    return sr1, sr2


def flash_clear_block_protection(handle, preserve_qe: Optional[bool] = None) -> Union[int, tuple[int, int]]:
    """
    清除块保护位。
    - MX25V4035F: SR bit[5:2] 为 BP3~BP0，bit6 为 QE。
    - GD25Q40C: SR1 bit[6:2] 为 BP4~BP0，SR2 bit6 为 CMP、bit1 为 QE。
    返回清除前状态：MX 返回 SR；GD 返回 (SR1, SR2)。
    """
    profile = flash_get_profile(handle, strict=False)
    layout = profile.get("status_layout")

    if layout == "gd25q40c":
        if preserve_qe is None:
            preserve_qe = False
        return gd25q40c_clear_block_protection(handle, preserve_qe=bool(preserve_qe))

    # 默认/旧逻辑：兼容 MX25V4035F
    if preserve_qe is None:
        preserve_qe = True
    sr = flash_read_status(handle)
    qe = sr & 0x40 if preserve_qe else 0
    new_sr = qe  # 清 SRWD 与 BP 位，WIP/WEL 为 volatile 位，写入无效
    if (sr & 0xFC) != new_sr:
        flash_write_status(handle, new_sr)
    return sr


def flash_chip_erase(handle, cmd: int = FLASH_CMD_CE,
                     timeout_s: float = 30.0) -> None:
    """全片擦除。MX25V4035F 可用 0xC7 或 0x60。"""
    flash_write_enable(handle)
    spi_write_with_cmd(handle, cmd=cmd)
    flash_wait_ready(handle, timeout_s=timeout_s, interval_s=0.05)


def flash_sector_erase_4k(handle, addr: int, timeout_s: float = 5.0) -> None:
    flash_write_enable(handle)
    spi_write_with_cmd(handle, cmd=FLASH_CMD_SE_4K, addr=addr & 0xFFFFFF, addr_len=FIELDLEN_TYPE.FIELD_THREE)
    flash_wait_ready(handle, timeout_s=timeout_s, interval_s=0.01)


def flash_read(handle, addr: int, length: int, fast: bool = False) -> list[int]:
    """读取 Flash array。默认 03h 普通读；fast=True 使用 0Bh，并发送 1 byte dummy。"""
    if length <= 0:
        return []
    if fast:
        return spi_read_with_cmd(handle, cmd=FLASH_CMD_FAST_READ, addr=addr & 0xFFFFFF,
                                 addr_len=FIELDLEN_TYPE.FIELD_THREE, dummy_len=FIELDLEN_TYPE.FIELD_ONE,
                                 length=length)
    return spi_read_with_cmd(handle, cmd=FLASH_CMD_READ, addr=addr & 0xFFFFFF,
                             addr_len=FIELDLEN_TYPE.FIELD_THREE, length=length)


def flash_page_program(handle, addr: int, data: Union[bytes, bytearray, Iterable[int]],
                       page_size: int = 256, timeout_s: float = 2.0) -> None:
    """写一页内数据。长度必须 <= page_size，且不能跨页。"""
    data_list = _to_u8_list(data)
    if not data_list:
        return
    if len(data_list) > page_size:
        raise ValueError(f"Page Program 单次长度不能超过 {page_size} 字节")
    page_off = addr % page_size
    if page_off + len(data_list) > page_size:
        raise ValueError("Page Program 不能跨 256-byte page 边界，请拆分后写入")

    flash_write_enable(handle)
    spi_write_with_cmd(handle, cmd=FLASH_CMD_PP, addr=addr & 0xFFFFFF,
                       addr_len=FIELDLEN_TYPE.FIELD_THREE, data=data_list)
    flash_wait_ready(handle, timeout_s=timeout_s, interval_s=0.001)


def flash_program_bytes(handle, data: Union[bytes, bytearray, Iterable[int]],
                        base_addr: int = 0,
                        erase: Union[str, None] = "chip",
                        verify: bool = True,
                        clear_protection: bool = True,
                        page_size: int = 256,
                        sector_size: int = 4096,
                        flash_size: Optional[int] = 512 * 1024,
                        progress: Optional[Callable[[int, int], None]] = None,
                        verify_progress: Optional[Callable[[int, int], None]] = None,
                        show_checksum: bool = True,
                        program_ff_pages: bool = True) -> dict:
    """
    顺序烧录 bytes 到 SPI NOR Flash，并可显示源数据/读回数据 checksum。

    erase:
      "chip"   = 先全片擦除
      "sector" = 按覆盖范围做 4KB sector erase
      None/False = 不擦除，要求目标区域已擦干净

    progress(done, total): 可选烧录进度回调，单位 Byte。
    verify_progress(done, total): 可选校验读回进度回调，单位 Byte。
    show_checksum=True: 打印 Length / CRC32 / SUM32 / SHA256。
    program_ff_pages=True: 默认不跳过全 0xFF 页，逐页忠实发送 Page Program；
                           设置 False 时恢复旧行为，即擦除后跳过全 0xFF 页以节省时间。

    返回：
      verify=True  时返回读回数据 checksum。
      verify=False 时返回源数据 checksum。
    """
    data_bytes = bytes(_to_u8_list(data))
    total = len(data_bytes)
    if total == 0:
        raise ValueError("待写入数据为空")

    profile = flash_get_profile(handle, strict=False)
    if flash_size is None and isinstance(profile.get("size"), int):
        flash_size = int(profile["size"])
    if page_size == 256 and isinstance(profile.get("page_size"), int):
        page_size = int(profile["page_size"])
    if sector_size == 4096 and isinstance(profile.get("sector_size"), int):
        sector_size = int(profile["sector_size"])

    if flash_size is not None and base_addr + total > flash_size:
        raise ValueError(f"写入范围超出 flash_size={flash_size}，base=0x{base_addr:X}, len={total}")

    source_info = checksum_bytes(data_bytes)
    if show_checksum:
        print(f"检测到 Flash: {profile['name']} / JEDEC={bytes_to_hex(profile['jedec_id'])}")
        print_checksum("源数据", source_info)
        print(f"写入范围: 0x{base_addr:06X} ~ 0x{base_addr + total - 1:06X}")

    flash_wait_ready(handle)

    if clear_protection:
        if show_checksum:
            print("清除块保护位...")
        flash_clear_block_protection(handle)

    erased_before_program = False
    if erase == "chip":
        if show_checksum:
            print("Chip Erase...")
        flash_chip_erase(handle, timeout_s=30.0)
        erased_before_program = True
    elif erase == "sector":
        start_sector = base_addr // sector_size
        end_sector = (base_addr + total - 1) // sector_size
        if show_checksum:
            print(f"Sector Erase: sector {start_sector} ~ {end_sector}")
        for sec in range(start_sector, end_sector + 1):
            flash_sector_erase_4k(handle, sec * sector_size)
            if progress:
                # 擦除阶段没有 byte done 概念；这里保持旧行为，不改变回调签名。
                progress(0, total)
        erased_before_program = True
    elif erase in (None, False, "none"):
        if show_checksum:
            print("跳过擦除：请确认目标区域已经为 0xFF")
    else:
        raise ValueError("erase 只能是 'chip'、'sector'、None/False/'none'")

    # v1.6 默认不跳过任何 bin 覆盖范围内的 page。
    # 旧版为了节省时间，在 chip/sector erase 后会跳过全 FF page；
    # 如需恢复该优化，可显式传入 program_ff_pages=False。
    skip_ff_pages = (not program_ff_pages) and erased_before_program

    if show_checksum:
        if skip_ff_pages:
            print("开始 Page Program...（已启用全 FF 页跳过优化）")
        else:
            print("开始 Page Program...（不跳过全 FF 页，逐页写入整个 Bin 覆盖范围）")
    if progress:
        progress(0, total)

    written_pages = 0
    skipped_ff_pages = 0
    for off in range(0, total, page_size):
        page = data_bytes[off: off + page_size]
        if skip_ff_pages and all(b == 0xFF for b in page):
            skipped_ff_pages += 1
        else:
            flash_page_program(handle, base_addr + off, page, page_size=page_size)
            written_pages += 1
        if progress:
            progress(min(off + len(page), total), total)

    if show_checksum:
        print(f"Page Program 完成：实际发送 Page Program {written_pages} 页，跳过全 FF 页 {skipped_ff_pages} 页")

    if verify:
        if show_checksum:
            print("开始读回逐字节校验...")
        read_info = verify_flash_bytes(
            handle,
            data_bytes,
            base_addr=base_addr,
            expected_info=source_info,
            progress=verify_progress,
            show_checksum=show_checksum,
        )
        return read_info

    return source_info


def flash_program_file(handle, file_path: str,
                       base_addr: int = 0,
                       erase: Union[str, None] = "chip",
                       verify: bool = True,
                       clear_protection: bool = True,
                       flash_size: Optional[int] = 512 * 1024,
                       progress: Optional[Callable[[int, int], None]] = None,
                       verify_progress: Optional[Callable[[int, int], None]] = None,
                       show_checksum: bool = True,
                       program_ff_pages: bool = True) -> dict:
    """从 bin 文件顺序烧录到 Flash，并显示文件和读回 checksum。"""
    file_info = checksum_file(file_path)
    if show_checksum:
        print(f"文件: {file_path}")
        print_checksum("文件校验", file_info)
    with open(file_path, "rb") as f:
        data = f.read()
    # 这里继续调用 flash_program_bytes；它会再次给出“源数据”校验，便于在日志中定位。
    return flash_program_bytes(
        handle,
        data,
        base_addr=base_addr,
        erase=erase,
        verify=verify,
        clear_protection=clear_protection,
        flash_size=flash_size,
        progress=progress,
        verify_progress=verify_progress,
        show_checksum=show_checksum,
        program_ff_pages=program_ff_pages,
    )


def verify_flash_bytes(handle, expected: Union[bytes, bytearray, Iterable[int]],
                       base_addr: int = 0,
                       chunk_size: int = 4096,
                       expected_info: Optional[dict] = None,
                       progress: Optional[Callable[[int, int], None]] = None,
                       show_checksum: bool = True) -> dict:
    """
    读回 Flash 并与 expected 做逐字节比较，同时返回/显示读回 checksum。
    """
    expected_bytes = bytes(_to_u8_list(expected))
    total = len(expected_bytes)
    if expected_info is None:
        expected_info = checksum_bytes(expected_bytes)

    ctx = ChecksumContext()
    if progress:
        progress(0, total)

    for off in range(0, total, chunk_size):
        chunk = expected_bytes[off: off + chunk_size]
        got = bytes(flash_read(handle, base_addr + off, len(chunk)))
        ctx.update(got)
        if got != chunk:
            read_info = ctx.digest()
            if show_checksum:
                print_checksum("预期数据", expected_info)
                print_checksum("读回数据(截至失败处)", read_info)
            for i, (a, b) in enumerate(zip(got, chunk)):
                if a != b:
                    bad_addr = base_addr + off + i
                    raise RuntimeError(
                        f"校验失败：addr=0x{bad_addr:06X}, read=0x{a:02X}, expected=0x{b:02X}"
                    )
            raise RuntimeError(f"校验失败：addr=0x{base_addr + off:06X} 附近长度不一致")
        if progress:
            progress(min(off + len(chunk), total), total)

    read_info = ctx.digest()
    if show_checksum:
        print_checksum("预期数据", expected_info)
        print_checksum("读回数据", read_info)
        print("校验结果: PASS，读回内容与源数据完全一致")
    return read_info


def verify_flash_file(handle, file_path: str,
                      base_addr: int = 0,
                      chunk_size: int = 4096,
                      progress: Optional[Callable[[int, int], None]] = None,
                      show_checksum: bool = True) -> dict:
    """用文件内容校验 Flash，返回读回 checksum。"""
    expected_info = checksum_file(file_path)
    if show_checksum:
        print(f"校验文件: {file_path}")
        print_checksum("文件校验", expected_info)
    with open(file_path, "rb") as f:
        expected = f.read()
    return verify_flash_bytes(
        handle,
        expected,
        base_addr=base_addr,
        chunk_size=chunk_size,
        expected_info=expected_info,
        progress=progress,
        show_checksum=show_checksum,
    )


def flash_checksum(handle,
                   base_addr: int = 0,
                   length: int = 512 * 1024,
                   chunk_size: int = 4096,
                   progress: Optional[Callable[[int, int], None]] = None,
                   show_checksum: bool = True) -> dict:
    """只读取 Flash 并计算 checksum，不保存文件。"""
    if length < 0:
        raise ValueError("length 不能小于 0")
    ctx = ChecksumContext()
    if progress:
        progress(0, length)
    for off in range(0, length, chunk_size):
        n = min(chunk_size, length - off)
        if n <= 0:
            break
        chunk = bytes(flash_read(handle, base_addr + off, n))
        ctx.update(chunk)
        if progress:
            progress(min(off + n, length), length)
    info = ctx.digest()
    if show_checksum:
        print(f"读取范围: 0x{base_addr:06X} ~ 0x{base_addr + length - 1:06X}" if length else f"读取范围: 空")
        print_checksum("Flash 读取校验", info)
    return info


def flash_read_to_file(handle, file_path: str,
                       base_addr: int = 0,
                       length: int = 512 * 1024,
                       chunk_size: int = 4096,
                       progress: Optional[Callable[[int, int], None]] = None,
                       show_checksum: bool = True) -> dict:
    """把 Flash 内容读出保存为 bin 文件，并返回/显示读出数据 checksum。"""
    if length < 0:
        raise ValueError("length 不能小于 0")
    ctx = ChecksumContext()
    if progress:
        progress(0, length)
    with open(file_path, "wb") as f:
        for off in range(0, length, chunk_size):
            n = min(chunk_size, length - off)
            if n <= 0:
                break
            chunk = bytes(flash_read(handle, base_addr + off, n))
            f.write(chunk)
            ctx.update(chunk)
            if progress:
                progress(min(off + n, length), length)
    info = ctx.digest()
    if show_checksum:
        print(f"读出文件: {file_path}")
        print(f"读取范围: 0x{base_addr:06X} ~ 0x{base_addr + length - 1:06X}" if length else f"读取范围: 空")
        print_checksum("读出数据", info)
    return info


# -----------------------------------------------------------------------------
# 示例：不要直接执行烧录，避免误操作。复制到自己的脚本中按需修改。
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    print("JTool Python library loaded.")
    print("Raw devices:")
    print(scan_devices_raw())
    print("\n示例：")
    print("  from jtoollib import *")
    print("  h = open_device(idx=0, dev_type=DevTypeEnum.dev_spi)")
    print("  flash_print_info(h)  # MX25V4035F=C2 23 13；GD25Q40C=C8 40 13")
    print("  # flash_program_file(h, 'your.bin', base_addr=0, erase='chip', verify=True)")
    print("  # close_device(h)")
