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
 | 2 bytes addr | 256 bytes data - append 0s otherwise | 1 byte ETX
'''

import sys
import pmt
import zmq
import time
import numpy as np
from tqdm import trange
_debug = 0          # set to zero to turn off diagnostics

# create a PUSH socket
PUSH_BPSK_ADDR = "tcp://127.0.0.1:1234"
PUSH_STATS_CMD = "tcp://127.0.0.1:1237"

push_context = zmq.Context()
push_sock = push_context.socket(zmq.PUSH)
push_sock.bind(PUSH_BPSK_ADDR)

push_cmd_sock = push_context.socket(zmq.PUSH)
push_cmd_sock.bind(PUSH_STATS_CMD)

if len(sys.argv) == 1:
    repeat = True
    limit = 1
else:
    repeat = False
    limit = int(sys.argv[1])

cnt = 0
slp = 1

# Change address to any 16 bit integer (2 uint8 values)
addr = divmod(1, 1 << 8)

payload_len = 256  # NEW: 256-byte payload

if not repeat:
    for i in trange(limit):
        if not repeat:
            ch = "Drone Is Up"
            cnt += 1
        else:
            ch = input("Enter message: ")
        
        if ch == 'q':
            break
        
        # Pad or trim to 256 bytes
        payload = ch.ljust(payload_len, '\0')[:payload_len]

        vec = np.array([ord(c) for c in payload], np.uint8)
        
        # Add address at beginning
        vec = np.insert(vec, 0, addr)

        # ETX character at end
        vec = np.insert(vec, len(vec), 35)

        print(f"Sending: {vec}")

        push_sock.send(pmt.serialize_str(
            pmt.cons(pmt.make_dict(), pmt.pmt_to_python.numpy_to_uvector(vec))
        ))

        time.sleep(1.1)
        
        push_cmd_sock.send(pmt.serialize_str(pmt.to_pmt(('reset', 1))))

else:
    while 1:
        # Example 256-byte message
        ch = ("This is a 256-byte meaningful text block designed to fit exactly within the required size. "
              "It demonstrates how carefully chosen words and spacing can create a readable paragraph while "
              "also meeting strict length limits. Such constraints are common in coding.")

        # Pad or trim to 256 bytes
        payload = ch.ljust(payload_len, '\0')[:payload_len]

        vec = np.array([ord(c) for c in payload], np.uint8)
        
        # Add address
        vec = np.insert(vec, 0, addr)

        # ETX
        vec = np.insert(vec, len(vec), 35)

        print(f"Sending: {vec}")

        push_sock.send(pmt.serialize_str(
            pmt.cons(pmt.make_dict(), pmt.pmt_to_python.numpy_to_uvector(vec))
        ))

        time.sleep(0.2)
        
        push_cmd_sock.send(pmt.serialize_str(pmt.to_pmt(('reset', 1))))
    
push_sock.close()

# Send status report message to receiver
push_cmd_sock.send(pmt.serialize_str(
    pmt.cons(pmt.make_dict(), pmt.pmt_to_python.numpy_to_uvector(np.array([np.uint8(1), np.uint8(limit)])))
))

