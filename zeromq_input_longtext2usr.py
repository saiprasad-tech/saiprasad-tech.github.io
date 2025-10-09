#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: One-time USRP Transmission
# Author: harshad
# GNU Radio version: v3.11.0.0git-489-g76831245

import sys
import pmt
import zmq
import time
import numpy as np
from tqdm import trange

_debug = 0          # set to zero to turn off diagnostics

# USRP PUSH sockets
PUSH_TX_ADDR = "tcp://127.0.0.1:1234"
PUSH_STATS_CMD = "tcp://127.0.0.1:1237"

push_context = zmq.Context()
push_sock = push_context.socket(zmq.PUSH)
push_sock.bind(PUSH_TX_ADDR)

push_cmd_sock = push_context.socket(zmq.PUSH)
push_cmd_sock.bind(PUSH_STATS_CMD)

# Repeat control for filling buffer
repeat_packet_count = 10   # repeat 10 times internally to avoid underflow
sleep_time = 0.002         # 2 ms delay between repeats

# Change address to any 16-bit integer (2 uint8 values)
addr = divmod(1, 1 << 8)

# Your text message (max ~200 bytes)
long_text = (
    "Drone Is Up and Everything is Running Smoothly! "
    "Battery status nominal, motors responsive, communication strong..."
)

# Convert text to byte array
vec = np.array([ord(c) for c in long_text], np.uint8)
vec = np.insert(vec, 0, addr)          # Add 2-byte address
vec = np.insert(vec, len(vec), 35)     # ETX character
vec = np.insert(vec, len(vec), np.zeros(200 - len(vec)))  # Pad to 200 bytes

print(f"Prepared 200-byte packet: {vec}")

# Send the packet multiple times internally to fill the USRP buffer
for _ in range(repeat_packet_count):
    push_sock.send(pmt.serialize_str(pmt.cons(pmt.make_dict(),
                                             pmt.pmt_to_python.numpy_to_uvector(vec))))
    time.sleep(sleep_time)  # short delay

# Send a reset/status message
push_cmd_sock.send(pmt.serialize_str(pmt.to_pmt(('reset', 1))))

# Close TX socket
push_sock.close()

# Send status report message to receiver
push_cmd_sock.send(
    pmt.serialize_str(
        pmt.cons(
            pmt.make_dict(),
            pmt.pmt_to_python.numpy_to_uvector(np.array([np.uint8(1), np.uint8(1)]))
        )
    )
)
print("Transmission complete: one logical message sent.")

