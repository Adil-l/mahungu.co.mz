#!/usr/bin/env python3
"""Percussão original para o vídeo, com batida nas passagens. python3 video/som.py historia.json som.wav"""
import json, sys, wave
import numpy as np
h = json.load(open(sys.argv[1])); R = 48000; N = int(h['fim'] * R); a = np.zeros(N + R); rng = np.random.default_rng(4)
def poe(s, t, v):
    i = int(t * R)
    if 0 <= i < N: a[i:i + len(s)] += v * s[:len(a) - i]
def tom(f, d, queda=0.0):
    t = np.arange(int(d * R)) / R
    return np.sin(2 * np.pi * (f * t + queda * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 5 / d) * np.minimum(1, t * 400)
def chocalho(d=.05):
    x = rng.standard_normal(int(d * R)); x = np.diff(x, prepend=0); return x * np.exp(-np.arange(len(x)) / R * 5 / d)
def sopro(d=.42):
    n = int(d * R); x = np.convolve(rng.standard_normal(n), np.ones(24) / 24, 'same'); return x * np.sin(np.pi * np.arange(n) / n) ** 2 * 3
cortes = [c['ate'] for c in h['cenas']]; b = 60 / 104 / 2; ult = cortes[-1]
notas = [196, 0, 246.9, 293.7, 0, 246.9, 329.6, 293.7]
for k in range(int(h['fim'] / b)):
    t = k * b
    if any(0 < c - t < .3 for c in cortes): continue          # um instante de ar antes de cada passagem
    if t < ult + .1:
        poe(chocalho(), t, .10 if k % 2 else .16)
        if k % 8 in (0, 3, 6): poe(tom(62, .3, 60), t, .8)
        if k % 8 in (2, 5): poe(tom(210, .12, 90), t, .28)
    f = notas[k % 8]
    if f and t < ult + 1.6: poe(tom(f, .45) + .35 * tom(2 * f, .45), t, .17)
for c in cortes: poe(sopro(), c - .4, .35); poe(tom(48, .6, 90), c + .45, 1.0)
for i, f in enumerate((196, 246.9, 293.7, 392)): poe(tom(f, 2.2), ult + .75 + i * .05, .2)
a = a[:N]; fim = int(.5 * R); a[-fim:] *= np.linspace(1, 0, fim); a = np.tanh(a * 1.1); a *= .8 / abs(a).max()
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((a * 32767).astype('<i2').tobytes())
