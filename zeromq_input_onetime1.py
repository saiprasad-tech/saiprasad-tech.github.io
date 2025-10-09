#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: Not titled yet
# Author: harshad
# GNU Radio version: v3.11.0.0git-489-g76831245

# zmq_PUSH_PULL_server.py

'''
 Packet payload 
 | 2 bytes addr | 200 bytes data - append 0s otherwise |
'''

import sys
import pmt
import zmq
import time
import numpy as np

# Create a PUSH socket
PUSH_BPSK_ADDR = "tcp://127.0.0.1:1234"
PUSH_STATS_CMD = "tcp://127.0.0.1:1237"

push_context = zmq.Context()
push_sock = push_context.socket(zmq.PUSH)
push_sock.bind(PUSH_BPSK_ADDR)

push_cmd_sock = push_context.socket(zmq.PUSH)
push_cmd_sock.bind(PUSH_STATS_CMD)

# Transmission count
if len(sys.argv) == 1:
    limit = 1
else:
    limit = int(sys.argv[1])

# Change address to any 16-bit integer (2 uint8 values)
addr = divmod(1, 1 << 8)

# Text message (fits within 200-byte payload)
text_message = (
    "Drone Is Up and Everything is Running Smoothly! "
    "Battery nominal, motors responsive, communication link strong."
    
)

# Convert text to bytes
vec = np.array([ord(c) for c in text_message], np.uint8)

# Add 2-byte address at the start
vec = np.insert(vec, 0, addr)

# Add ETX character at the end
vec = np.insert(vec, len(vec), 35)

# Pad with zeros to make total length 200 bytes
vec = np.insert(vec, len(vec), np.zeros(200 - len(vec), dtype=np.uint8))

print(f"Sending: {vec}")

# Send once
push_sock.send(pmt.serialize_str(
    pmt.cons(
        pmt.make_dict(),
        pmt.pmt_to_python.numpy_to_uvector(vec)
    )
))

# Small delay to ensure data is sent
time.sleep(0.3)

# Send reset/status command
push_cmd_sock.send(pmt.serialize_str(pmt.to_pmt(('reset', 1))))

# Close socket after sending
push_sock.close()

# Send final status report message to receiver
push_cmd_sock.send(
    pmt.serialize_str(
        pmt.cons(
            pmt.make_dict(),
            pmt.pmt_to_python.numpy_to_uvector(
                np.array([np.uint8(1), np.uint8(limit)])
            )
        )
    )
)
