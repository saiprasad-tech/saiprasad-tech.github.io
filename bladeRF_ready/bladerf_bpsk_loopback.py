#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# BPSK Loopback (bladeRF via gr-osmosdr)
# - Uses osmosdr bladeRF source/sink
# - ZMQ PULL for payloads
# - Packet Tx/Rx with FEC, RRC, Costas/PFB timing
# Requirements: GNU Radio 3.10+, gr-osmosdr (libbladeRF)

import math
import signal
import sys

from gnuradio import gr
from gnuradio import blocks
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import digital
from gnuradio import fec
from gnuradio import pdu
from gnuradio import zeromq
import osmosdr

from .packet_tx import packet_tx
from .packet_rx import packet_rx
from .msg_parser_epy_block import blk as MsgParserBlk

class bladerf_bpsk_loopback(gr.top_block):
    def __init__(self, device_args="bladerf=0"):
        gr.top_block.__init__(self, "BPSK Loopback (bladeRF)", catch_exceptions=True)

        # PHY params
        self.sps = sps = 4
        self.samp_rate = samp_rate = 600e3
        self.freq = freq = 915e6
        self.alpha = alpha = 0.6
        self.nfilts = nfilts = 32
        self.pad_start = pad_start = 100
        self.pad_end = pad_end = 100
        self.tx_gain = tx_gain = 40
        self.rx_gain = rx_gain = 30
        self.lb = lb = 2*math.pi/sps/100
        self.pfs = pfs = sps*2+1

        # Constellation and FEC
        self.Const = Const = digital.constellation_calcdist(
            digital.psk_2()[0], digital.psk_2()[1], 2, 1,
            digital.constellation.AMPLITUDE_NORMALIZATION
        ).base()
        self.Const.set_npwr(1.0)
        self.Const.gen_soft_dec_lut(8)

        self.hdr_format = digital.header_format_counter(
            digital.packet_utils.default_access_code, 3, Const.bits_per_symbol()
        )
        rep = 3
        k = 7
        rate = 2
        polys = [109, 79]

        enc_hdr = fec.repetition_encoder_make(128, rep)
        dec_hdr = fec.repetition_decoder.make(self.hdr_format.header_nbits(), rep, 0.5)
        enc = fec.cc_encoder_make(8000, k, rate, polys, 0, fec.CC_TERMINATED, False)
        dec = fec.cc_decoder.make(8000, k, rate, polys, 0, (-1), fec.CC_TERMINATED, False)

        # ZMQ sources
        self.zmq_cmd = zeromq.pull_msg_source('tcp://127.0.0.1:1237', 100, False)
        self.zmq_payload = zeromq.pull_msg_source('tcp://127.0.0.1:1234', 100, False)

        # bladeRF via osmosdr
        self.src = osmosdr.source(args=f"numchan=1 {device_args}")
        self.src.set_sample_rate(samp_rate)
        self.src.set_center_freq(freq, 0)
        self.src.set_bandwidth(samp_rate, 0)
        self.src.set_gain_mode(False, 0)
        self.src.set_gain(rx_gain, 0)

        self.snk = osmosdr.sink(args=f"numchan=1 {device_args}")
        self.snk.set_sample_rate(samp_rate)
        self.snk.set_center_freq(freq, 0)
        self.snk.set_bandwidth(samp_rate, 0)
        self.snk.set_gain(tx_gain, 0)

        # Packet Tx/Rx blocks
        self.tx = packet_tx(
            hdr_const=Const,
            hdr_enc=enc_hdr,
            hdr_format=self.hdr_format,
            pad_end=pad_end,
            pad_start=pad_start,
            pld_const=Const,
            pld_enc=enc,
            psf_taps=[],  # internal taps unused; we add explicit RRC below
            sps=sps,
        )
        self.rx = packet_rx(
            eb=alpha,
            hdr_const=Const,
            hdr_dec=dec_hdr,
            hdr_format=self.hdr_format,
            pld_const=Const,
            pld_dec=dec,
            psf_taps=firdes.root_raised_cosine(nfilts, nfilts*samp_rate, samp_rate / sps, alpha, (11*sps*nfilts)),
            sps=sps,
        )

        # TX RRC and amplitude
        self.tx_rrc = filter.fir_filter_ccf(
            1, firdes.root_raised_cosine(1.0, samp_rate, samp_rate/sps, alpha, 11*sps)
        )
        self.tx_amp = blocks.multiply_const_cc(1.0)

        # RX helper: FLL + light RRC before packet_rx (optional but helpful)
        self.fll = digital.fll_band_edge_cc(sps, alpha, pfs, lb)
        self.rx_rrc = filter.fir_filter_ccf(1, firdes.root_raised_cosine(2, samp_rate, samp_rate/sps, alpha, 11*sps))

        # Message path: CRC-OK PDUs to file and parser
        self.pdu_to_stream = pdu.pdu_to_stream_b(pdu.EARLY_BURST_APPEND, 64)
        self.rx_file = blocks.file_sink(gr.sizeof_char, 'Receive.txt', False)
        self.rx_file.set_unbuffered(False)

        self.parser = MsgParserBlk(verbose=False, addr=1)

        # Connections
        self.msg_connect(self.zmq_payload, 'out', self.tx, 'in')
        self.msg_connect(self.rx, 'pkt out', self.pdu_to_stream, 'pdus')
        self.connect(self.pdu_to_stream, self.rx_file)
        self.msg_connect(self.rx, 'pkt out', self.parser, 'data_in')
        self.msg_connect(self.zmq_cmd, 'out', self.parser, 'cmd_in')

        self.connect(self.tx, 0, self.tx_amp, 0)
        self.connect(self.tx_amp, 0, self.tx_rrc, 0)
        self.connect(self.tx_rrc, 0, self.snk, 0)

        self.connect(self.src, 0, self.fll, 0)
        self.connect(self.fll, 0, self.rx_rrc, 0)
        self.connect(self.rx_rrc, 0, self.rx, 0)


def main():
    tb = bladerf_bpsk_loopback()
    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()
        sys.exit(0)
    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)
    tb.start()
    try:
        input('Press Enter to quit: ')
    except EOFError:
        pass
    tb.stop()
    tb.wait()

if __name__ == '__main__':
    main()