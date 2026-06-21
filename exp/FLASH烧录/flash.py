# SPI NOR Flash 设备层。
# 当前内置 GD25Q40C 和 MX25V4035F；通过 register_flash_profile() 可扩充型号。
import hashlib
import time
import zlib
from enum import Enum
from typing import Callable, Iterable, Optional, Union

import jtoollib as _bus

FIELDLEN_TYPE = _bus.FIELDLEN_TYPE
bytes_to_hex = _bus.bytes_to_hex
spi_read_with_cmd = _bus.spi_read_with_cmd
spi_write_with_cmd = _bus.spi_write_with_cmd
_to_u8_list = _bus._to_u8_list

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


class FlashModel(str, Enum):
    """当前支持的 Flash IC 型号。创建 Flash 对象时必须显式指定。"""
    GD25Q40C = "GD25Q40C"
    MX25V4035F = "MX25V4035F"


SUPPORTED_FLASH = {
    (0xC2, 0x23, 0x13): {
        "model": FlashModel.MX25V4035F,
        "name": "Macronix MX25V4035F",
        "vendor": "Macronix",
        "size": 512 * 1024,
        "address_size": 3,
        "page_size": 256,
        "sector_size": 4096,
        "qpp_cmd": FLASH_CMD_QPP_MX,
        "status_layout": "mx25v4035f",
    },
    (0xC8, 0x40, 0x13): {
        "model": FlashModel.GD25Q40C,
        "name": "GigaDevice GD25Q40C",
        "vendor": "GigaDevice",
        "size": 512 * 1024,
        "address_size": 3,
        "page_size": 256,
        "sector_size": 4096,
        "qpp_cmd": FLASH_CMD_QPP_GD,
        "status_layout": "gd25q40c",
    },
}


def register_flash_profile(jedec_id, *, model: Union[FlashModel, str],
                           name: str, vendor: str,
                           size: int, address_size: int,
                           page_size: int = 256, sector_size: int = 4096,
                           qpp_cmd=None, status_layout: str = "generic",
                           **extra) -> dict:
    """注册新的 SPI NOR 型号；后续识别和烧录流程会自动使用该配置。"""
    key = tuple(int(v) & 0xFF for v in jedec_id)
    if len(key) != 3:
        raise ValueError("JEDEC ID 必须包含 3 个字节")
    if size <= 0 or page_size <= 0 or sector_size <= 0:
        raise ValueError("size/page_size/sector_size 必须大于 0")
    if address_size not in (3, 4):
        raise ValueError("address_size 只能是 3 或 4 字节")
    if size > (1 << (8 * address_size)):
        raise ValueError(f"size={size} 超出 {address_size} 字节地址范围")
    profile = {
        "model": model,
        "name": name,
        "vendor": vendor,
        "size": int(size),
        "address_size": int(address_size),
        "page_size": int(page_size),
        "sector_size": int(sector_size),
        "qpp_cmd": qpp_cmd,
        "status_layout": status_layout,
    }
    profile.update(extra)
    SUPPORTED_FLASH[key] = profile
    return dict(profile)


def get_flash_profile_by_model(model: Union[FlashModel, str]) -> dict:
    """根据显式型号取得配置，不执行硬件访问。"""
    selected = model.value if isinstance(model, FlashModel) else str(model).strip()
    if not selected:
        raise ValueError("Flash 型号不能为空")
    for jedec_id, profile in SUPPORTED_FLASH.items():
        configured = profile.get("model")
        configured_name = configured.value if isinstance(configured, FlashModel) else str(configured)
        if configured_name.casefold() == selected.casefold():
            result = dict(profile)
            result["jedec_id"] = jedec_id
            return result
    supported = ", ".join(
        value.value if isinstance(value, FlashModel) else str(value)
        for value in (item.get("model") for item in SUPPORTED_FLASH.values())
    )
    raise ValueError(f"不支持的 Flash 型号 {model!r}；可选型号：{supported}")


def _address_field(addr: int, address_size: int, length: int = 1):
    """校验地址范围并返回 (address, FIELDLEN_TYPE)。"""
    if address_size not in (3, 4):
        raise ValueError("address_size 只能是 3 或 4 字节")
    addr = int(addr)
    length = int(length)
    if addr < 0 or length < 0:
        raise ValueError("addr 和 length 不能小于 0")
    limit = 1 << (8 * address_size)
    if addr >= limit or (length and addr + length > limit):
        raise ValueError(
            f"地址范围 0x{addr:X}~0x{addr + max(length - 1, 0):X} "
            f"超出 {address_size} 字节地址字段"
        )
    return addr, FIELDLEN_TYPE(address_size)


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
            "address_size": 3,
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
    print(
        f"Flash: {profile['name']}, size={size_s}, "
        f"address={profile.get('address_size', 3)}B, "
        f"page={profile.get('page_size')}B, sector={profile.get('sector_size')}B"
    )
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


def flash_clear_block_protection(handle, preserve_qe: Optional[bool] = None,
                                 profile: Optional[dict] = None) -> Union[int, tuple[int, int]]:
    """
    清除块保护位。
    - MX25V4035F: SR bit[5:2] 为 BP3~BP0，bit6 为 QE。
    - GD25Q40C: SR1 bit[6:2] 为 BP4~BP0，SR2 bit6 为 CMP、bit1 为 QE。
    返回清除前状态：MX 返回 SR；GD 返回 (SR1, SR2)。
    """
    profile = dict(profile) if profile is not None else flash_get_profile(handle, strict=False)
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


def flash_sector_erase_4k(handle, addr: int, timeout_s: float = 5.0,
                          address_size: int = 3) -> None:
    addr, addr_len = _address_field(addr, address_size)
    flash_write_enable(handle)
    spi_write_with_cmd(handle, cmd=FLASH_CMD_SE_4K, addr=addr, addr_len=addr_len)
    flash_wait_ready(handle, timeout_s=timeout_s, interval_s=0.01)


def flash_read(handle, addr: int, length: int, fast: bool = False,
               address_size: int = 3) -> list[int]:
    """读取 Flash array。默认 03h 普通读；fast=True 使用 0Bh，并发送 1 byte dummy。"""
    if length <= 0:
        return []
    addr, addr_len = _address_field(addr, address_size, length)
    if fast:
        return spi_read_with_cmd(handle, cmd=FLASH_CMD_FAST_READ, addr=addr,
                                 addr_len=addr_len, dummy_len=FIELDLEN_TYPE.FIELD_ONE,
                                 length=length)
    return spi_read_with_cmd(handle, cmd=FLASH_CMD_READ, addr=addr,
                             addr_len=addr_len, length=length)


def flash_page_program(handle, addr: int, data: Union[bytes, bytearray, Iterable[int]],
                       page_size: int = 256, timeout_s: float = 2.0,
                       address_size: int = 3) -> None:
    """写一页内数据。长度必须 <= page_size，且不能跨页。"""
    data_list = _to_u8_list(data)
    if not data_list:
        return
    if len(data_list) > page_size:
        raise ValueError(f"Page Program 单次长度不能超过 {page_size} 字节")
    page_off = addr % page_size
    if page_off + len(data_list) > page_size:
        raise ValueError("Page Program 不能跨 256-byte page 边界，请拆分后写入")
    addr, addr_len = _address_field(addr, address_size, len(data_list))

    flash_write_enable(handle)
    spi_write_with_cmd(handle, cmd=FLASH_CMD_PP, addr=addr,
                       addr_len=addr_len, data=data_list)
    flash_wait_ready(handle, timeout_s=timeout_s, interval_s=0.001)


def flash_program_bytes(handle, data: Union[bytes, bytearray, Iterable[int]],
                        base_addr: int = 0,
                        erase: Union[str, None] = "chip",
                        verify: bool = True,
                        clear_protection: bool = True,
                        page_size: int = 256,
                        sector_size: int = 4096,
                        flash_size: Optional[int] = None,
                        progress: Optional[Callable[[int, int], None]] = None,
                        verify_progress: Optional[Callable[[int, int], None]] = None,
                        show_checksum: bool = True,
                        program_ff_pages: bool = True,
                        profile: Optional[dict] = None) -> dict:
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

    profile = dict(profile) if profile is not None else flash_get_profile(handle, strict=False)
    if flash_size is None and isinstance(profile.get("size"), int):
        flash_size = int(profile["size"])
    if page_size == 256 and isinstance(profile.get("page_size"), int):
        page_size = int(profile["page_size"])
    if sector_size == 4096 and isinstance(profile.get("sector_size"), int):
        sector_size = int(profile["sector_size"])
    address_size = int(profile.get("address_size", 3))
    _address_field(base_addr, address_size, total)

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
        flash_clear_block_protection(handle, profile=profile)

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
            flash_sector_erase_4k(
                handle, sec * sector_size, address_size=address_size
            )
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
            flash_page_program(
                handle, base_addr + off, page,
                page_size=page_size, address_size=address_size
            )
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
            address_size=address_size,
        )
        return read_info

    return source_info


def flash_program_file(handle, file_path: str,
                       base_addr: int = 0,
                       erase: Union[str, None] = "chip",
                       verify: bool = True,
                       clear_protection: bool = True,
                       flash_size: Optional[int] = None,
                       progress: Optional[Callable[[int, int], None]] = None,
                       verify_progress: Optional[Callable[[int, int], None]] = None,
                       show_checksum: bool = True,
                       program_ff_pages: bool = True,
                       profile: Optional[dict] = None) -> dict:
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
        profile=profile,
    )


def verify_flash_bytes(handle, expected: Union[bytes, bytearray, Iterable[int]],
                       base_addr: int = 0,
                       chunk_size: int = 4096,
                       expected_info: Optional[dict] = None,
                       progress: Optional[Callable[[int, int], None]] = None,
                       show_checksum: bool = True,
                       address_size: int = 3) -> dict:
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
        got = bytes(flash_read(
            handle, base_addr + off, len(chunk), address_size=address_size
        ))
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
                      show_checksum: bool = True,
                      address_size: int = 3) -> dict:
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
        address_size=address_size,
    )


def flash_checksum(handle,
                   base_addr: int = 0,
                   length: int = 512 * 1024,
                   chunk_size: int = 4096,
                   progress: Optional[Callable[[int, int], None]] = None,
                   show_checksum: bool = True,
                   address_size: int = 3) -> dict:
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
        chunk = bytes(flash_read(
            handle, base_addr + off, n, address_size=address_size
        ))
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
                       show_checksum: bool = True,
                       address_size: int = 3) -> dict:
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
            chunk = bytes(flash_read(
                handle, base_addr + off, n, address_size=address_size
            ))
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



class Flash:
    """绑定一个由 jtoollib.open_device() 打开的 SPI 句柄和显式 IC 型号。"""

    def __init__(self, handle, model: Union[FlashModel, str], verify_jedec: bool = True):
        self.handle = handle
        self.profile = get_flash_profile_by_model(model)
        self.model = self.profile["model"]
        self.model_name = self.model.value if isinstance(self.model, FlashModel) else str(self.model)
        self.jedec_id = tuple(flash_read_id(handle))
        expected = tuple(self.profile["jedec_id"])
        if verify_jedec and self.jedec_id != expected:
            raise RuntimeError(
                f"Flash 型号不匹配：指定 {self.model_name}，"
                f"期望 JEDEC={bytes_to_hex(expected)}，"
                f"实际 JEDEC={bytes_to_hex(self.jedec_id)}"
            )

    @property
    def size(self) -> int:
        return int(self.profile["size"])

    @property
    def page_size(self) -> int:
        return int(self.profile["page_size"])

    @property
    def address_size(self) -> int:
        return int(self.profile["address_size"])

    @property
    def sector_size(self) -> int:
        return int(self.profile["sector_size"])

    def print_info(self) -> dict:
        print(f"指定型号: {self.model_name}")
        print(f"JEDEC ID: {bytes_to_hex(self.jedec_id)}")
        print(
            f"Flash: {self.profile['name']}, size={human_size(self.size)}, "
            f"address={self.address_size}B, page={self.page_size}B, "
            f"sector={self.sector_size}B"
        )
        result = dict(self.profile)
        result["jedec_id"] = self.jedec_id
        return result

    def read(self, addr: int, length: int, fast: bool = False) -> list[int]:
        return flash_read(
            self.handle, addr, length,
            fast=fast, address_size=self.address_size
        )

    def read_status(self) -> int:
        return flash_read_status(self.handle)

    def clear_block_protection(self, preserve_qe: Optional[bool] = None):
        return flash_clear_block_protection(
            self.handle, preserve_qe=preserve_qe, profile=self.profile
        )

    def chip_erase(self, timeout_s: float = 30.0) -> None:
        flash_chip_erase(self.handle, timeout_s=timeout_s)

    def sector_erase(self, addr: int, timeout_s: float = 5.0) -> None:
        flash_sector_erase_4k(
            self.handle, addr,
            timeout_s=timeout_s, address_size=self.address_size
        )

    def page_program(self, addr: int, data, timeout_s: float = 2.0) -> None:
        flash_page_program(
            self.handle, addr, data,
            page_size=self.page_size, timeout_s=timeout_s,
            address_size=self.address_size
        )

    def program_bytes(self, data, **kwargs) -> dict:
        kwargs.setdefault("page_size", self.page_size)
        kwargs.setdefault("sector_size", self.sector_size)
        kwargs.setdefault("flash_size", self.size)
        kwargs["profile"] = self.profile
        return flash_program_bytes(self.handle, data, **kwargs)

    def program_file(self, file_path: str, **kwargs) -> dict:
        kwargs.setdefault("flash_size", self.size)
        kwargs["profile"] = self.profile
        return flash_program_file(self.handle, file_path, **kwargs)

    def verify_bytes(self, expected, **kwargs) -> dict:
        kwargs.setdefault("address_size", self.address_size)
        return verify_flash_bytes(self.handle, expected, **kwargs)

    def verify_file(self, file_path: str, **kwargs) -> dict:
        kwargs.setdefault("address_size", self.address_size)
        return verify_flash_file(self.handle, file_path, **kwargs)

    def checksum(self, **kwargs) -> dict:
        kwargs.setdefault("length", self.size)
        kwargs.setdefault("address_size", self.address_size)
        return flash_checksum(self.handle, **kwargs)

    def read_to_file(self, file_path: str, **kwargs) -> dict:
        kwargs.setdefault("length", self.size)
        kwargs.setdefault("address_size", self.address_size)
        return flash_read_to_file(self.handle, file_path, **kwargs)


if __name__ == "__main__":
    print("Flash library loaded.")
    print("Supported JEDEC IDs:")
    for jedec, profile in SUPPORTED_FLASH.items():
        print(f"  {bytes_to_hex(jedec)}: {profile['name']}")
