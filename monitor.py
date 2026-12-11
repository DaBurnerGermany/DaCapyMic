"""Independent monitoring of the virtual cable recording endpoint."""
import sounddevice as sd
import numpy as np
import queue

class Monitor:
    def __init__(self):
        self.input = self.output = None
        self.blocks = queue.Queue(maxsize=8)
        self.gain = .25
        self.peak = 0.
    @staticmethod
    def devices(kind):
        return {f'{i}: {d["name"]} ({sd.query_hostapis(d["hostapi"])["name"]})': i for i,d in enumerate(sd.query_devices()) if d[f'max_{kind}_channels'] > 0}
    @staticmethod
    def refresh_devices():
        # PortAudio caches endpoint defaults; refresh only with monitor stopped.
        sd._terminate()
        sd._initialize()

    @staticmethod
    def default_output():
        for api in sd.query_hostapis():
            if "wasapi" in api["name"].lower():
                index = api["default_output_device"]
                if index >= 0:
                    return index
        return int(sd.default.device[1])

    def start(self, source, target, rate):
        self.stop()
        self.blocks = queue.Queue(maxsize=8)
        def capture(data, frames, time, status):
            self.peak = float(np.max(np.abs(data)))
            try: self.blocks.put_nowait(data.copy())
            except queue.Full:
                try: self.blocks.get_nowait()
                except queue.Empty: pass
        def play(data, frames, time, status):
            data.fill(0)
            try: block = self.blocks.get_nowait()
            except queue.Empty: return
            n = min(frames, len(block))
            data[:n] = np.clip(block[:n] * self.gain, -1, 1)
        try:
            self.input = sd.InputStream(device=source, channels=1, samplerate=rate, blocksize=512, dtype='float32', callback=capture)
            channels = min(2, sd.query_devices(target)['max_output_channels'])
            self.output = sd.OutputStream(device=target, channels=channels, samplerate=rate, blocksize=512, dtype='float32', callback=play)
            self.input.start(); self.output.start()
        except Exception:
            self.stop(); raise
    def stop(self):
        for stream in (self.output, self.input):
            if stream is not None:
                try: stream.abort(); stream.close()
                except Exception: pass
        self.input = self.output = None
        self.peak = 0.
