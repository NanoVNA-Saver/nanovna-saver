#  NanoVNASaver
#
#  Unified RF spectrum catalog organized by Domain and Region (EU/CZ, US, All).
#  Shared by both Marker Bands (shaded regions + channel stats) and Standalone Markers.
#  SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from dataclasses import dataclass

from ..Formatting import format_frequency_short


@dataclass(frozen=True)
class RFDomain:
    id: str
    label: str


@dataclass(frozen=True)
class RFSet:
    id: str
    domain: str
    regions: tuple[str, ...]  # subset of ("EU", "US")
    name: str
    start_hz: int
    stop_hz: int
    color: str
    channels: tuple[tuple[str, int], ...]

    def range_label(self) -> str:
        return (
            f"{format_frequency_short(self.start_hz)}"
            f"-{format_frequency_short(self.stop_hz)}"
        )

    def matches_region(self, region: str) -> bool:
        if region == "ALL":
            return True
        return region in self.regions


REGIONS: tuple[tuple[str, str], ...] = (
    ("EU", "EU / CZ (CE, IARU R1)"),
    ("US", "US (FCC, IARU R2)"),
    ("ALL", "All regions"),
)

DOMAINS: tuple[RFDomain, ...] = (
    RFDomain("fpv", "FPV / RC"),
    RFDomain("ham", "HAM"),
    RFDomain("free", "PMR / CB / Free"),
    RFDomain("iot", "IoT / ISM"),
    RFDomain("wifi", "Wi-Fi"),
    RFDomain("rf", "GNSS / Cell / RF"),
    RFDomain("custom", "Custom"),
)

BOTH = ("EU", "US")
EU_ONLY = ("EU",)
US_ONLY = ("US",)

RF_CATALOG: tuple[RFSet, ...] = (
    # =========================================================================
    # FPV / RC
    # =========================================================================
    RFSet(
        id="o4_51g",
        domain="fpv",
        regions=BOTH,
        name="DJI O4 5.1 GHz",
        start_hz=5_170_000_000,
        stop_hz=5_250_000_000,
        color="#38bdf8",
        channels=(
            ("Ch36", 5_180_000_000),
            ("Ch40", 5_200_000_000),
            ("Ch44", 5_220_000_000),
            ("Ch48", 5_240_000_000),
        ),
    ),
    RFSet(
        id="o4_58g",
        domain="fpv",
        regions=BOTH,
        name="DJI O4 5.8 GHz",
        start_hz=5_725_000_000,
        stop_hz=5_850_000_000,
        color="#f59e0b",
        channels=(
            ("Ch1", 5_768_500_000),
            ("Ch2", 5_789_500_000),
            ("40/60", 5_794_500_000),
            ("Ch3", 5_814_500_000),
        ),
    ),
    RFSet(
        id="fpv_raceband",
        domain="fpv",
        regions=BOTH,
        name="FPV 5.8G Raceband (R1-R8)",
        start_hz=5_645_000_000,
        stop_hz=5_945_000_000,
        color="#22c55e",
        channels=(
            ("R1", 5_658_000_000),
            ("R2", 5_695_000_000),
            ("R3", 5_732_000_000),
            ("R4", 5_769_000_000),
            ("R5", 5_806_000_000),
            ("R6", 5_843_000_000),
            ("R7", 5_880_000_000),
            ("R8", 5_917_000_000),
        ),
    ),
    RFSet(
        id="fpv_fatshark",
        domain="fpv",
        regions=BOTH,
        name="FPV 5.8G FatShark (F1-F8)",
        start_hz=5_730_000_000,
        stop_hz=5_890_000_000,
        color="#a78bfa",
        channels=(
            ("F1", 5_740_000_000),
            ("F2", 5_760_000_000),
            ("F3", 5_780_000_000),
            ("F4", 5_800_000_000),
            ("F5", 5_820_000_000),
            ("F6", 5_840_000_000),
            ("F7", 5_860_000_000),
            ("F8", 5_880_000_000),
        ),
    ),
    RFSet(
        id="fpv_boscam_a",
        domain="fpv",
        regions=BOTH,
        name="FPV 5.8G Boscam A (A1-A8)",
        start_hz=5_715_000_000,
        stop_hz=5_875_000_000,
        color="#fb7185",
        channels=(
            ("A8", 5_725_000_000),
            ("A7", 5_745_000_000),
            ("A6", 5_765_000_000),
            ("A5", 5_785_000_000),
            ("A4", 5_805_000_000),
            ("A3", 5_825_000_000),
            ("A2", 5_845_000_000),
            ("A1", 5_865_000_000),
        ),
    ),
    RFSet(
        id="fpv_boscam_b",
        domain="fpv",
        regions=BOTH,
        name="FPV 5.8G Boscam B (B1-B8)",
        start_hz=5_723_000_000,
        stop_hz=5_876_000_000,
        color="#14b8a6",
        channels=(
            ("B1", 5_733_000_000),
            ("B2", 5_752_000_000),
            ("B3", 5_771_000_000),
            ("B4", 5_790_000_000),
            ("B5", 5_809_000_000),
            ("B6", 5_828_000_000),
            ("B7", 5_847_000_000),
            ("B8", 5_866_000_000),
        ),
    ),
    RFSet(
        id="fpv_boscam_e",
        domain="fpv",
        regions=BOTH,
        name="FPV 5.8G Boscam E (E1-E8)",
        start_hz=5_635_000_000,
        stop_hz=5_955_000_000,
        color="#38bdf8",
        channels=(
            ("E4", 5_645_000_000),
            ("E3", 5_665_000_000),
            ("E2", 5_685_000_000),
            ("E1", 5_705_000_000),
            ("E5", 5_885_000_000),
            ("E6", 5_905_000_000),
            ("E7", 5_925_000_000),
            ("E8", 5_945_000_000),
        ),
    ),
    RFSet(
        id="fpv_lowband",
        domain="fpv",
        regions=BOTH,
        name="FPV 5.4G Lowband (L1-L8)",
        start_hz=5_350_000_000,
        stop_hz=5_635_000_000,
        color="#f59e0b",
        channels=(
            ("L1", 5_362_000_000),
            ("L2", 5_399_000_000),
            ("L3", 5_436_000_000),
            ("L4", 5_473_000_000),
            ("L5", 5_510_000_000),
            ("L6", 5_547_000_000),
            ("L7", 5_584_000_000),
            ("L8", 5_621_000_000),
        ),
    ),
    RFSet(
        id="fpv_13g",
        domain="fpv",
        regions=BOTH,
        name="FPV 1.3 GHz Video",
        start_hz=1_200_000_000,
        stop_hz=1_360_000_000,
        color="#fb7185",
        channels=(
            ("1240", 1_240_000_000),
            ("1258", 1_258_000_000),
            ("1280", 1_280_000_000),
            ("1320", 1_320_000_000),
            ("1360", 1_360_000_000),
        ),
    ),
    RFSet(
        id="elrs_24g",
        domain="fpv",
        regions=BOTH,
        name="ELRS / RC 2.4 GHz",
        start_hz=2_400_000_000,
        stop_hz=2_483_500_000,
        color="#14b8a6",
        channels=(
            ("Lo", 2_405_000_000),
            ("Mid", 2_442_000_000),
            ("Hi", 2_479_000_000),
        ),
    ),
    RFSet(
        id="elrs_868_eu",
        domain="fpv",
        regions=EU_ONLY,
        name="ELRS / Crossfire 868 MHz (EU)",
        start_hz=863_000_000,
        stop_hz=870_000_000,
        color="#38bdf8",
        channels=(
            ("866", 866_000_000),
            ("868", 868_000_000),
            ("869.5", 869_500_000),
        ),
    ),
    RFSet(
        id="elrs_915_us",
        domain="fpv",
        regions=US_ONLY,
        name="ELRS / Crossfire 915 MHz (US)",
        start_hz=902_000_000,
        stop_hz=928_000_000,
        color="#38bdf8",
        channels=(
            ("905", 905_000_000),
            ("915", 915_000_000),
            ("925", 925_000_000),
        ),
    ),
    # =========================================================================
    # AMATEUR RADIO (HAM) — IARU Region 1 (EU) & Region 2 (US)
    # =========================================================================
    RFSet(
        id="ham_160m_eu",
        domain="ham",
        regions=EU_ONLY,
        name="160m HF (EU 1.81-2.00 MHz)",
        start_hz=1_810_000,
        stop_hz=2_000_000,
        color="#38bdf8",
        channels=(
            ("CW", 1_830_000),
            ("FT8", 1_840_000),
            ("SSB", 1_900_000),
        ),
    ),
    RFSet(
        id="ham_160m_us",
        domain="ham",
        regions=US_ONLY,
        name="160m HF (US 1.80-2.00 MHz)",
        start_hz=1_800_000,
        stop_hz=2_000_000,
        color="#38bdf8",
        channels=(
            ("CW", 1_825_000),
            ("FT8", 1_840_000),
            ("SSB", 1_900_000),
        ),
    ),
    RFSet(
        id="ham_80m_eu",
        domain="ham",
        regions=EU_ONLY,
        name="80m HF (EU 3.50-3.80 MHz)",
        start_hz=3_500_000,
        stop_hz=3_800_000,
        color="#22c55e",
        channels=(
            ("CW", 3_530_000),
            ("FT8", 3_573_000),
            ("SSB", 3_700_000),
        ),
    ),
    RFSet(
        id="ham_80m_us",
        domain="ham",
        regions=US_ONLY,
        name="80m HF (US 3.50-4.00 MHz)",
        start_hz=3_500_000,
        stop_hz=4_000_000,
        color="#22c55e",
        channels=(
            ("CW", 3_530_000),
            ("FT8", 3_573_000),
            ("SSB", 3_850_000),
        ),
    ),
    RFSet(
        id="ham_60m_eu",
        domain="ham",
        regions=EU_ONLY,
        name="60m HF (EU WRC-15)",
        start_hz=5_351_500,
        stop_hz=5_366_500,
        color="#14b8a6",
        channels=(
            ("CW", 5_353_000),
            ("FT8", 5_357_000),
            ("SSB", 5_362_000),
        ),
    ),
    RFSet(
        id="ham_60m_us",
        domain="ham",
        regions=US_ONLY,
        name="60m HF (US 5 Channels)",
        start_hz=5_330_500,
        stop_hz=5_406_500,
        color="#14b8a6",
        channels=(
            ("Ch1", 5_332_000),
            ("Ch2", 5_348_000),
            ("Ch3", 5_358_500),
            ("Ch4", 5_373_000),
            ("Ch5", 5_405_000),
        ),
    ),
    RFSet(
        id="ham_40m_eu",
        domain="ham",
        regions=EU_ONLY,
        name="40m HF (EU 7.00-7.20 MHz)",
        start_hz=7_000_000,
        stop_hz=7_200_000,
        color="#f59e0b",
        channels=(
            ("CW", 7_030_000),
            ("FT8", 7_074_000),
            ("SSB", 7_150_000),
        ),
    ),
    RFSet(
        id="ham_40m_us",
        domain="ham",
        regions=US_ONLY,
        name="40m HF (US 7.00-7.30 MHz)",
        start_hz=7_000_000,
        stop_hz=7_300_000,
        color="#f59e0b",
        channels=(
            ("CW", 7_030_000),
            ("FT8", 7_074_000),
            ("SSB", 7_200_000),
        ),
    ),
    RFSet(
        id="ham_30m",
        domain="ham",
        regions=BOTH,
        name="30m HF (10.10-10.15 MHz)",
        start_hz=10_100_000,
        stop_hz=10_150_000,
        color="#a78bfa",
        channels=(
            ("CW", 10_116_000),
            ("FT8", 10_136_000),
        ),
    ),
    RFSet(
        id="ham_20m",
        domain="ham",
        regions=BOTH,
        name="20m HF (14.00-14.35 MHz)",
        start_hz=14_000_000,
        stop_hz=14_350_000,
        color="#22c55e",
        channels=(
            ("CW", 14_060_000),
            ("FT8", 14_074_000),
            ("SSB", 14_200_000),
            ("SSB Hi", 14_300_000),
        ),
    ),
    RFSet(
        id="ham_17m",
        domain="ham",
        regions=BOTH,
        name="17m HF (18.068-18.168 MHz)",
        start_hz=18_068_000,
        stop_hz=18_168_000,
        color="#38bdf8",
        channels=(
            ("CW", 18_080_000),
            ("FT8", 18_100_000),
            ("SSB", 18_130_000),
        ),
    ),
    RFSet(
        id="ham_15m",
        domain="ham",
        regions=BOTH,
        name="15m HF (21.00-21.45 MHz)",
        start_hz=21_000_000,
        stop_hz=21_450_000,
        color="#fb7185",
        channels=(
            ("CW", 21_060_000),
            ("FT8", 21_074_000),
            ("SSB", 21_250_000),
        ),
    ),
    RFSet(
        id="ham_12m",
        domain="ham",
        regions=BOTH,
        name="12m HF (24.89-24.99 MHz)",
        start_hz=24_890_000,
        stop_hz=24_990_000,
        color="#14b8a6",
        channels=(
            ("CW", 24_906_000),
            ("FT8", 24_915_000),
            ("SSB", 24_950_000),
        ),
    ),
    RFSet(
        id="ham_10m",
        domain="ham",
        regions=BOTH,
        name="10m HF (28.00-29.70 MHz)",
        start_hz=28_000_000,
        stop_hz=29_700_000,
        color="#f59e0b",
        channels=(
            ("CW", 28_060_000),
            ("FT8", 28_074_000),
            ("SSB", 28_400_000),
            ("FM", 29_600_000),
        ),
    ),
    RFSet(
        id="ham_6m_eu",
        domain="ham",
        regions=EU_ONLY,
        name="6m VHF (EU 50-52 MHz)",
        start_hz=50_000_000,
        stop_hz=52_000_000,
        color="#38bdf8",
        channels=(
            ("CW", 50_090_000),
            ("SSB", 50_150_000),
            ("FT8", 50_313_000),
            ("FM", 51_510_000),
        ),
    ),
    RFSet(
        id="ham_6m_us",
        domain="ham",
        regions=US_ONLY,
        name="6m VHF (US 50-54 MHz)",
        start_hz=50_000_000,
        stop_hz=54_000_000,
        color="#38bdf8",
        channels=(
            ("CW", 50_090_000),
            ("SSB", 50_125_000),
            ("FT8", 50_313_000),
            ("FM", 52_525_000),
        ),
    ),
    RFSet(
        id="ham_2m_eu",
        domain="ham",
        regions=EU_ONLY,
        name="2m VHF (EU 144-146 MHz)",
        start_hz=144_000_000,
        stop_hz=146_000_000,
        color="#a78bfa",
        channels=(
            ("CW", 144_050_000),
            ("SSB", 144_300_000),
            ("APRS", 144_800_000),
            ("FM", 145_500_000),
        ),
    ),
    RFSet(
        id="ham_2m_us",
        domain="ham",
        regions=US_ONLY,
        name="2m VHF (US 144-148 MHz)",
        start_hz=144_000_000,
        stop_hz=148_000_000,
        color="#a78bfa",
        channels=(
            ("CW", 144_100_000),
            ("SSB", 144_200_000),
            ("APRS", 144_390_000),
            ("FM", 146_520_000),
        ),
    ),
    RFSet(
        id="ham_70cm_eu",
        domain="ham",
        regions=EU_ONLY,
        name="70cm UHF (EU 430-440 MHz)",
        start_hz=430_000_000,
        stop_hz=440_000_000,
        color="#fb7185",
        channels=(
            ("SSB", 432_200_000),
            ("FM", 433_500_000),
            ("Sat", 435_500_000),
            ("Rpt", 438_500_000),
        ),
    ),
    RFSet(
        id="ham_70cm_us",
        domain="ham",
        regions=US_ONLY,
        name="70cm UHF (US 420-450 MHz)",
        start_hz=420_000_000,
        stop_hz=450_000_000,
        color="#fb7185",
        channels=(
            ("SSB", 432_100_000),
            ("Sat", 435_500_000),
            ("FM", 446_000_000),
        ),
    ),
    RFSet(
        id="ham_23cm",
        domain="ham",
        regions=BOTH,
        name="23cm SHF (1.24-1.30 GHz)",
        start_hz=1_240_000_000,
        stop_hz=1_300_000_000,
        color="#14b8a6",
        channels=(
            ("SSB", 1_296_200_000),
            ("FM", 1_297_500_000),
        ),
    ),
    RFSet(
        id="ham_13cm",
        domain="ham",
        regions=BOTH,
        name="13cm SHF (2.30-2.45 GHz)",
        start_hz=2_300_000_000,
        stop_hz=2_450_000_000,
        color="#22c55e",
        channels=(
            ("SSB", 2_320_200_000),
            ("QO-100", 2_400_250_000),
        ),
    ),
    RFSet(
        id="ham_6cm_eu",
        domain="ham",
        regions=EU_ONLY,
        name="6cm SHF (EU 5.65-5.85 GHz)",
        start_hz=5_650_000_000,
        stop_hz=5_850_000_000,
        color="#f59e0b",
        channels=(
            ("NB", 5_760_200_000),
            ("WB", 5_800_000_000),
        ),
    ),
    RFSet(
        id="ham_6cm_us",
        domain="ham",
        regions=US_ONLY,
        name="6cm SHF (US 5.65-5.925 GHz)",
        start_hz=5_650_000_000,
        stop_hz=5_925_000_000,
        color="#f59e0b",
        channels=(
            ("NB", 5_760_200_000),
            ("WB", 5_850_000_000),
        ),
    ),
    # =========================================================================
    # PMR / CB / COUNTRY-SPECIFIC LICENSE-FREE
    # =========================================================================
    RFSet(
        id="pmr446_eu",
        domain="free",
        regions=EU_ONLY,
        name="PMR446 (EU Ch1-Ch16)",
        start_hz=446_000_000,
        stop_hz=446_200_000,
        color="#22c55e",
        channels=(
            ("Ch1", 446_006_250),
            ("Ch4", 446_043_750),
            ("Ch8", 446_093_750),
            ("Ch12", 446_143_750),
            ("Ch16", 446_193_750),
        ),
    ),
    RFSet(
        id="cb_27",
        domain="free",
        regions=BOTH,
        name="CB 27 MHz (Ch1-Ch40)",
        start_hz=26_965_000,
        stop_hz=27_405_000,
        color="#f59e0b",
        channels=(
            ("Ch1", 26_965_000),
            ("Ch9", 27_065_000),
            ("Ch19", 27_185_000),
            ("Ch40", 27_405_000),
        ),
    ),
    RFSet(
        id="cz_vor16_vhf",
        domain="free",
        regions=EU_ONLY,
        name="CZ Shared VHF (VO-R/16)",
        start_hz=172_600_000,
        stop_hz=173_100_000,
        color="#38bdf8",
        channels=(
            ("V1", 172_650_000),
            ("V2", 172_725_000),
            ("V3", 172_950_000),
            ("V4", 172_975_000),
            ("V5", 173_050_000),
        ),
    ),
    RFSet(
        id="cz_vor16_uhf",
        domain="free",
        regions=EU_ONLY,
        name="CZ Shared UHF (VO-R/16)",
        start_hz=448_450_000,
        stop_hz=449_850_000,
        color="#a78bfa",
        channels=(
            ("U1", 448_490_000),
            ("U2", 448_570_000),
            ("U3", 448_610_000),
            ("U4", 449_770_000),
            ("U5", 449_810_000),
        ),
    ),
    RFSet(
        id="lpd433_eu",
        domain="free",
        regions=EU_ONLY,
        name="LPD433 (EU Ch1-Ch69)",
        start_hz=433_075_000,
        stop_hz=434_775_000,
        color="#14b8a6",
        channels=(
            ("Ch1", 433_075_000),
            ("Ch35", 433_925_000),
            ("Ch69", 434_775_000),
        ),
    ),
    RFSet(
        id="frs_gmrs_us",
        domain="free",
        regions=US_ONLY,
        name="FRS / GMRS (US 462/467 MHz)",
        start_hz=462_550_000,
        stop_hz=467_725_000,
        color="#22c55e",
        channels=(
            ("Ch1", 462_562_500),
            ("Ch8", 467_562_500),
            ("Ch15", 462_550_000),
            ("Ch22", 462_725_000),
        ),
    ),
    RFSet(
        id="murs_us",
        domain="free",
        regions=US_ONLY,
        name="MURS (US 151-154 MHz)",
        start_hz=151_800_000,
        stop_hz=154_650_000,
        color="#38bdf8",
        channels=(
            ("Ch1", 151_820_000),
            ("Ch2", 151_880_000),
            ("Ch3", 151_940_000),
            ("Ch4", 154_570_000),
            ("Ch5", 154_600_000),
        ),
    ),
    # =========================================================================
    # IoT / LPWAN / ISM
    # =========================================================================
    RFSet(
        id="lora_868_eu",
        domain="iot",
        regions=EU_ONLY,
        name="Meshtastic / LoRa 868 (EU)",
        start_hz=863_000_000,
        stop_hz=870_000_000,
        color="#38bdf8",
        channels=(
            ("LoRa1", 868_100_000),
            ("LoRa2", 868_300_000),
            ("LoRa3", 868_500_000),
            ("Mesh", 869_525_000),
        ),
    ),
    RFSet(
        id="lora_915_us",
        domain="iot",
        regions=US_ONLY,
        name="Meshtastic / LoRa 915 (US)",
        start_hz=902_000_000,
        stop_hz=928_000_000,
        color="#38bdf8",
        channels=(
            ("Mesh", 906_875_000),
            ("Mid", 915_000_000),
            ("Hi", 923_300_000),
        ),
    ),
    RFSet(
        id="ism_433_eu",
        domain="iot",
        regions=EU_ONLY,
        name="Meshtastic / ISM 433 (EU)",
        start_hz=433_050_000,
        stop_hz=434_790_000,
        color="#22c55e",
        channels=(
            ("LoRa", 433_175_000),
            ("Mesh", 433_875_000),
            ("ASK", 433_920_000),
        ),
    ),
    RFSet(
        id="ble_zigbee_24g",
        domain="iot",
        regions=BOTH,
        name="BLE / Zigbee / Thread 2.4G",
        start_hz=2_400_000_000,
        stop_hz=2_483_500_000,
        color="#a78bfa",
        channels=(
            ("BLE37", 2_402_000_000),
            ("BLE38", 2_426_000_000),
            ("Z20", 2_450_000_000),
            ("BLE39", 2_480_000_000),
        ),
    ),
    RFSet(
        id="nfc_1356",
        domain="iot",
        regions=BOTH,
        name="NFC / HF RFID 13.56 MHz",
        start_hz=13_553_000,
        stop_hz=13_567_000,
        color="#f59e0b",
        channels=(("NFC", 13_560_000),),
    ),
    # =========================================================================
    # WI-FI
    # =========================================================================
    RFSet(
        id="wifi_24g",
        domain="wifi",
        regions=BOTH,
        name="Wi-Fi 2.4 GHz (Ch1-Ch13)",
        start_hz=2_400_000_000,
        stop_hz=2_484_000_000,
        color="#38bdf8",
        channels=(
            ("Ch1", 2_412_000_000),
            ("Ch6", 2_437_000_000),
            ("Ch11", 2_462_000_000),
            ("Ch13", 2_472_000_000),
        ),
    ),
    RFSet(
        id="wifi_5g_unii1",
        domain="wifi",
        regions=BOTH,
        name="Wi-Fi 5G U-NII-1",
        start_hz=5_150_000_000,
        stop_hz=5_250_000_000,
        color="#22c55e",
        channels=(
            ("Ch36", 5_180_000_000),
            ("Ch40", 5_200_000_000),
            ("Ch44", 5_220_000_000),
            ("Ch48", 5_240_000_000),
        ),
    ),
    RFSet(
        id="wifi_5g_unii2",
        domain="wifi",
        regions=BOTH,
        name="Wi-Fi 5G U-NII-2",
        start_hz=5_250_000_000,
        stop_hz=5_725_000_000,
        color="#a78bfa",
        channels=(
            ("Ch52", 5_260_000_000),
            ("Ch64", 5_320_000_000),
            ("Ch100", 5_500_000_000),
            ("Ch140", 5_700_000_000),
        ),
    ),
    RFSet(
        id="wifi_5g_unii3",
        domain="wifi",
        regions=BOTH,
        name="Wi-Fi 5G U-NII-3",
        start_hz=5_725_000_000,
        stop_hz=5_850_000_000,
        color="#f59e0b",
        channels=(
            ("Ch149", 5_745_000_000),
            ("Ch157", 5_785_000_000),
            ("Ch165", 5_825_000_000),
        ),
    ),
    RFSet(
        id="wifi_6e_low",
        domain="wifi",
        regions=BOTH,
        name="Wi-Fi 6E Lower (5.925-6.3G)",
        start_hz=5_925_000_000,
        stop_hz=6_300_000_000,
        color="#fb7185",
        channels=(
            ("Ch1", 5_955_000_000),
            ("Ch17", 6_035_000_000),
            ("Ch33", 6_115_000_000),
            ("Ch49", 6_195_000_000),
            ("Ch65", 6_275_000_000),
        ),
    ),
    # =========================================================================
    # GNSS / CELLULAR / AVIATION / MARINE / BROADCAST
    # =========================================================================
    RFSet(
        id="gnss",
        domain="rf",
        regions=BOTH,
        name="GNSS (GPS L1/L2/L5, GLONASS)",
        start_hz=1_164_000_000,
        stop_hz=1_610_000_000,
        color="#38bdf8",
        channels=(
            ("L5", 1_176_450_000),
            ("L2", 1_227_600_000),
            ("L1/E1", 1_575_420_000),
            ("GLO", 1_602_000_000),
        ),
    ),
    RFSet(
        id="adsb_1090",
        domain="rf",
        regions=BOTH,
        name="ADS-B / Mode-S (1090 MHz)",
        start_hz=1_085_000_000,
        stop_hz=1_095_000_000,
        color="#f59e0b",
        channels=(("1090", 1_090_000_000),),
    ),
    RFSet(
        id="airband_vhf",
        domain="rf",
        regions=BOTH,
        name="Aviation VHF Airband",
        start_hz=118_000_000,
        stop_hz=137_000_000,
        color="#22c55e",
        channels=(
            ("Guard", 121_500_000),
            ("ATIS", 126_000_000),
            ("ATC", 132_000_000),
        ),
    ),
    RFSet(
        id="marine_vhf",
        domain="rf",
        regions=BOTH,
        name="Marine VHF (Ch16 & AIS)",
        start_hz=156_000_000,
        stop_hz=162_050_000,
        color="#14b8a6",
        channels=(
            ("Ch16", 156_800_000),
            ("AIS1", 161_975_000),
            ("AIS2", 162_025_000),
        ),
    ),
    RFSet(
        id="fm_broadcast",
        domain="rf",
        regions=BOTH,
        name="FM Broadcast (87.5-108 MHz)",
        start_hz=87_500_000,
        stop_hz=108_000_000,
        color="#fb7185",
        channels=(
            ("88M", 88_000_000),
            ("98M", 98_000_000),
            ("108M", 108_000_000),
        ),
    ),
    RFSet(
        id="dab_eu",
        domain="rf",
        regions=EU_ONLY,
        name="DAB+ Band III (EU)",
        start_hz=174_000_000,
        stop_hz=230_000_000,
        color="#38bdf8",
        channels=(
            ("5A", 174_928_000),
            ("10A", 209_936_000),
            ("12D", 229_072_000),
        ),
    ),
    RFSet(
        id="dvbt2_eu",
        domain="rf",
        regions=EU_ONLY,
        name="DVB-T2 UHF TV (EU)",
        start_hz=470_000_000,
        stop_hz=694_000_000,
        color="#f59e0b",
        channels=(
            ("Ch21", 474_000_000),
            ("Ch35", 586_000_000),
            ("Ch48", 690_000_000),
        ),
    ),
    RFSet(
        id="cell_eu",
        domain="rf",
        regions=EU_ONLY,
        name="4G / 5G Cellular (EU)",
        start_hz=790_000_000,
        stop_hz=3_800_000_000,
        color="#a78bfa",
        channels=(
            ("B20", 806_000_000),
            ("B8", 942_000_000),
            ("B3", 1_842_000_000),
            ("B7", 2_655_000_000),
            ("n78", 3_550_000_000),
        ),
    ),
    RFSet(
        id="cell_us",
        domain="rf",
        regions=US_ONLY,
        name="4G / 5G Cellular (US)",
        start_hz=617_000_000,
        stop_hz=3_980_000_000,
        color="#a78bfa",
        channels=(
            ("B71", 634_000_000),
            ("B12", 737_000_000),
            ("B2", 1_960_000_000),
            ("B66", 2_155_000_000),
            ("n77", 3_800_000_000),
        ),
    ),
)

_BY_ID: dict[str, RFSet] = {s.id: s for s in RF_CATALOG}


def get_rf_set(set_id: str) -> RFSet | None:
    return _BY_ID.get(set_id)


def catalog_sets(
    domain: str | None = None,
    region: str = "EU",
    query: str = "",
) -> list[RFSet]:
    q = query.strip().lower()
    out: list[RFSet] = []
    for item in RF_CATALOG:
        if not item.matches_region(region):
            continue
        if q:
            ch_txt = " ".join(
                f"{lbl} {hz / 1e6:g}" for lbl, hz in item.channels
            )
            hay = f"{item.name} {item.domain} {ch_txt}".lower()
            if q not in hay:
                continue
        elif domain is not None and item.domain != domain:
            continue
        out.append(item)
    return out
