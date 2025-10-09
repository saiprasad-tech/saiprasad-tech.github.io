#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import pmt
import zmq
import time
import numpy as np

PUSH_BPSK_ADDR = "tcp://127.0.0.1:1234"
PUSH_STATS_CMD = "tcp://127.0.0.1:1237"

push_context = zmq.Context()
push_sock = push_context.socket(zmq.PUSH)
push_sock.bind(PUSH_BPSK_ADDR)

push_cmd_sock = push_context.socket(zmq.PUSH)
push_cmd_sock.bind(PUSH_STATS_CMD)

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 1

addr_hi, addr_lo = divmod(1, 1 << 8)

text_message = (
    "Drone Is Up and Everything is Running Smoothly! "
    "Battery nominal, motors responsive, communication link strong."
)
vec = np.array([addr_hi, addr_lo] + [ord(c) for c in text_message] + [35], dtype=np.uint8)
if len(vec) < 200:
    vec = np.concatenate([vec, np.zeros(200 - len(vec), dtype=np.uint8)])
else:
    vec = vec[:200]

print(f"Sending bytes ({len(vec)}): {vec}")

payload = pmt.init_u8vector(len(vec), vec.tolist())
msg = pmt.cons(pmt.make_dict(), payload)
push_sock.send(pmt.serialize_str(msg))

time.sleep(0.3)

push_cmd_sock.send(pmt.serialize_str(pmt.to_pmt(('reset', 1))))

status_vec = pmt.init_u8vector(2, [1, limit])
status_msg = pmt.cons(pmt.make_dict(), status_vec)
push_cmd_sock.send(pmt.serialize_str(status_msg))