"""
Simple message parser for addressed payloads (first 2 bytes = addr)
"""

import pmt
import numpy as np
from gnuradio import gr

class blk(gr.basic_block):
    def __init__(self, verbose=False, addr=1):
        gr.basic_block.__init__(self,
            name='Py Message Parser',
            in_sig=None,
            out_sig=None)
        self.data_in = "data_in"
        self.cmd_in = "cmd_in"
        self.addr = addr
        self.verbose = verbose
        self.cnt = 0

        self.message_port_register_in(pmt.intern(self.data_in))
        self.message_port_register_in(pmt.intern(self.cmd_in))
        self.set_msg_handler(pmt.intern(self.data_in), self.handle_data)
        self.set_msg_handler(pmt.intern(self.cmd_in), self.handle_cmd)

    def handle_data(self, msg):
        a = pmt.to_python(msg)
        if not isinstance(a, tuple) or len(a) < 2:
            return
        chars = a[1]
        if len(chars) < 3:
            return
        addr = 256*chars[0] + chars[1]
        if addr != self.addr:
            return
        buf = []
        for i in chars[2:]:
            if i == 35:
                break
            buf.append(chr(i))
        s = ''.join(buf)
        self.cnt += 1
        print(f"Rx[{self.cnt}] addr={{addr}}: {{s}}")

    def handle_cmd(self, msg):
        try:
            m = pmt.to_python(msg)
            if isinstance(m, tuple) and len(m) >= 2 and m[0] == 'reset':
                if self.verbose:
                    print(f"Count = {{self.cnt}}/{{int(m[1])}}")
                self.cnt = 0
        except Exception:
            pass
