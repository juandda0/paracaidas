"""Quita del micrófono lo que suena por el parlante, usando la salida del PC como referencia.

PipeWire trae el cancelador de WebRTC, pero está hecho para llamadas: si suena algo mientras
hablas, te silencia a ti. Aquí se aprende con un filtro de Kalman cómo llega el parlante al
micrófono (retraso y rebotes), se resta, y una compuerta calla lo que sobra entre tus frases.
"""
import numpy as np

HZ = 16000
N = 256  # 16 ms por bloque
MARGEN = 4  # bloques que se retrasa el micrófono: la referencia siempre debe ir adelante
UMBRAL = -7.0  # dB sobre el eco previsto para creer que hablas tú
ANTICIPO = 4  # bloques que espera la compuerta, para no comerse el inicio de tu frase


class Eco:
    def __init__(self, cola=0.6):
        """cola: segundos de retraso más rebotes que cubre; un parlante Bluetooth tarda 0,15 a 0,4 s."""
        self.cola = cola
        m, f = int(np.ceil(cola * HZ / N)), N + 1
        self.X, self.W, self.P = np.zeros((m, f), complex), np.zeros((m, f), complex), np.ones((m, f))
        self.ref, self.e, self.y, self.sal = (np.zeros(N) for _ in range(4))
        self.S = np.full(f, 1e-3)
        self.Pe, self.Py, self.fuga, self.g = np.full(f, 1e-6), np.full(f, 1e-6), np.full(f, .5), np.ones(f)
        self.v = np.sqrt(np.hanning(2 * N + 1)[:2 * N])
        self.mic = [np.zeros(N)] * MARGEN
        self.espera = [np.zeros(N)] * ANTICIPO
        self.aprendido = 0  # bloques con sonido en el parlante
        self.abierta = 0
        self.sabe = False  # ¿ya aprendió cómo suena el parlante en este cuarto?
        self.em, self.ee, self.mejor = 1e-9, 1e-9, 0.0
        self.hz = slice(int(250 / HZ * 2 * N), int(4000 / HZ * 2 * N))

    def bloque(self, mic, ref):
        """Un bloque de N muestras de cada uno -> N muestras solo con tu voz."""
        self.mic.append(mic)
        d = self.mic.pop(0)
        # 1. Restar lo que el parlante debe estar metiendo en el micrófono.
        self.X = np.roll(self.X, 1, 0)
        self.X[0] = np.fft.rfft(np.concatenate([self.ref, ref]))
        self.ref = ref
        y = np.fft.irfft((self.X * self.W).sum(0))[N:]
        e = d - y
        E, X2 = np.fft.rfft(np.concatenate([np.zeros(N), e])), np.abs(self.X) ** 2
        suena = float((ref ** 2).mean()) > 1e-8
        self.aprendido += suena
        # Con el máximo, el filtro no se desajusta en el instante en que empiezas a hablar.
        self.S = np.maximum(.8 * self.S + .2 * np.abs(E) ** 2, np.abs(E) ** 2)
        K = self.P * np.conj(self.X) / (.5 * (X2 * self.P).sum(0) + self.S + 1e-6)
        dw = np.fft.irfft(K * E, axis=1)
        dw[:, N:] = 0
        self.W += np.fft.rfft(dw, axis=1)
        a = .9997 ** 2
        self.P = a * np.clip(1 - .5 * (K * self.X).real, 0, 1) * self.P + (1 - a) * (np.abs(self.W) ** 2 + 1e-6)
        # 2. Bajar, sin borrar, las bandas donde aún domina el resto del eco.
        Ew = np.fft.rfft(np.concatenate([self.e, e]) * self.v)
        Yw = np.fft.rfft(np.concatenate([self.y, y]) * self.v)
        self.e, self.y = e, y
        self.Pe = .6 * self.Pe + .4 * np.abs(Ew) ** 2
        self.Py = .6 * self.Py + .4 * np.abs(Yw) ** 2
        q = self.Pe / (self.Py + 1e-6)
        self.fuga = np.where(self.Py > 1e-4, np.where(q < self.fuga, .7 * self.fuga + .3 * q,
                                                      np.minimum(self.fuga * 1.004 + 1e-5, 1)), self.fuga)
        g = np.maximum(.12, 1 - 2 * self.fuga * self.Py / (self.Pe + 1e-9))
        self.g = np.maximum(g, .5 * self.g + .5 * g)
        o = np.fft.irfft(Ew * self.g) * self.v
        r, self.sal = o[:N] + self.sal, o[N:]
        # 3. Compuerta: pasa si lo que queda es comparable con el eco previsto, o si no hay eco.
        limpio = float((self.Pe * self.g ** 2)[self.hz].sum())
        eco = float(self.Py[self.hz].sum())
        self.medida = 10 * np.log10((limpio + 1e-9) / (eco + 1e-9))
        self.em, self.ee = .95 * self.em + .05 * float((d ** 2).mean()), .95 * self.ee + .05 * float((e ** 2).mean())
        if self.ee > 2 * self.em + 1e-8 and self.sabe:
            self.__init__(self.cola)  # cambió el parlante: lo aprendido estorba en vez de ayudar
            return np.zeros(N)
        self.mejor = max(self.mejor, 10 * np.log10((self.em + 1e-9) / (self.ee + 1e-9)))
        # Recién abierto, el eco aún no se conoce: si suena algo, calla hasta aprenderlo (1 a 2,5 s).
        self.sabe = self.sabe or self.aprendido > 150 or (self.aprendido > 20 and self.em > 5 * self.ee)
        duda = not self.sabe and float(np.abs(self.X[:30]).max()) > .05
        self.abierta = 0 if duda else 20 if self.medida > UMBRAL else max(0, self.abierta - 1)
        self.espera.append(r)
        r = self.espera.pop(0)
        return r if self.abierta else np.zeros(N)

    def resumen(self):
        """Para --probar-voz: cuánto sonido del parlante logra quitar en este cuarto."""
        return f", parlante -{self.mejor:.0f} dB" if self.aprendido > 60 else ""
