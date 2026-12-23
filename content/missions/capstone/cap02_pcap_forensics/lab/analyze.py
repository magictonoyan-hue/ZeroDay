import struct
from collections import Counter
from pathlib import Path


def analyze_incident(pcap_path: str, log_path: str) -> dict:
    # TODO: посчитай число пакетов в traffic.pcap и IP с ошибками 401 в access.log
    return {"top_ip": "", "pcap_packets": 0, "http_401_count": 0}
