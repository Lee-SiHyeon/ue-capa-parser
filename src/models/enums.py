"""Enumerations for UE Capability fields."""
from __future__ import annotations

from enum import Enum, IntEnum


class BwClass(str, Enum):
    """3GPP bandwidth class (A-F)."""
    NONE = ""
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"
    F = "F"


class Mimo(IntEnum):
    """MIMO layer count."""
    NONE = 0
    ONE = 1
    TWO = 2
    FOUR = 4
    EIGHT = 8


class Modulation(str, Enum):
    """Modulation scheme."""
    NONE = ""
    QPSK = "QPSK"
    QAM16 = "16QAM"
    QAM64 = "64QAM"
    QAM256 = "256QAM"


class Rat(str, Enum):
    """Radio Access Technology."""
    EUTRA = "EUTRA"
    NR = "NR"
    EUTRA_NR = "EUTRA-NR"


class UeType(str, Enum):
    """NR UE type."""
    EMBB = "eMBB"
    RED_CAP_R17 = "RedCap_R17"


class DuplexMode(str, Enum):
    """Duplex mode."""
    FDD = "FDD"
    TDD = "TDD"
    SDL = "SDL"
    SUL = "SUL"


class LinkDirection(str, Enum):
    """Link direction."""
    DL = "DL"
    UL = "UL"


class LogType(str, Enum):
    """Input log type identifier."""
    INVALID = ""
    H = "UE Capability Hex Dump"
    W = "Wireshark UE Capability Information"
    N = "NSG UE Capability Information"
    O = "OSIX UE Capability Information"
    QC = "QCAT UE Capability Information"
    Q = "QCAT 0xB0CD"
    QLTE = "0xB0CD hexdump"
    QNR = "0xB826 hexdump"
    T = "TEMS UE Capability Information"
    A = "Amarisoft UE Capability Information"
    C = "Carrier policy"
    CNR = "NR Cap Prune"
    E = "28874 nvitem binary"
    RF = "QCT Modem Capabilities"
    M = "MEDIATEK CA_COMB_INFO"
    MNR = "MEDIATEK NR Trace Log"
    SHLTE = "Shannon LTE UE Cap Config"
    SHNR = "Shannon NR UE Cap Config"
    P = "PCAP"
    NSG = "NSG baseband log json"
    DLF = "DLF baseband log"
    QMDL = "QMDL baseband log"
    HDF = "HDF baseband log"
    SDM = "SDM baseband log"
