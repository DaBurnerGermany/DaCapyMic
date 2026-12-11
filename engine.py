"""
engine.py
---------
Motor de processamento de áudio: carrega o plugin VST3 (DeepFilterNet)
e gerencia o AudioStream de entrada/saída. Não conhece interface gráfica
nem ícone de bandeja — apenas processa áudio.
"""

import os
import sys

from pedalboard import Pedalboard, load_plugin, NoiseGate, Gain, Compressor, Limiter
from pedalboard.io import AudioStream


def resource_path(relative_path: str) -> str:
    """
    Resolve um caminho relativo tanto rodando como script (.py) quanto
    rodando como executável empacotado pelo PyInstaller (onefile).

    Quando compilado com PyInstaller, os arquivos incluídos via --add-data
    são extraídos para uma pasta temporária apontada por sys._MEIPASS.
    """
    try:
        base_path = sys._MEIPASS  # criado pelo PyInstaller em tempo de execução
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# Caminho padrão do plugin, relativo à raiz do projeto (ou do .exe compilado)
DEFAULT_PLUGIN_PATH = resource_path(
    "PluginDeepFilter/DeepFilterNet-v2026.4.2.1-windows/VST3/"
    "DeepFilterNet.vst3/Contents/x86_64-win/DeepFilterNet.vst3"
)

# Opções comuns, úteis para popular combobox na interface
BUFFER_SIZE_OPTIONS = [64, 128, 256, 512, 1024, 2048]
SAMPLE_RATE_OPTIONS = [44100, 48000]
CHANNEL_OPTIONS = [1, 2]


class AudioEngine:
    """Encapsula o carregamento do plugin e o AudioStream do pedalboard."""

    def __init__(self, plugin_path: str = DEFAULT_PLUGIN_PATH):
        self.plugin_path = plugin_path
        self.board = None
        self.stream = None
        self._running = False

    # ------------------------------------------------------------------ #
    # Plugin
    # ------------------------------------------------------------------ #
    def load_plugin(self):
        """Carrega o VST3 e monta o Pedalboard. Lança exceção se falhar."""
        plugin = load_plugin(self.plugin_path)
        self.board = Pedalboard([plugin])
        return self.board

    # ------------------------------------------------------------------ #
    # Dispositivos
    # ------------------------------------------------------------------ #
    @staticmethod
    def list_input_devices():
        return list(AudioStream.input_device_names)

    @staticmethod
    def list_output_devices():
        return list(AudioStream.output_device_names)

    # ------------------------------------------------------------------ #
    # Stream
    # ------------------------------------------------------------------ #
    def start(
        self,
        input_device_name: str,
        output_device_name: str,
        buffer_size: int = 512,
        num_input_channels: int = 1,
        num_output_channels: int = 1,
        sample_rate: int = 48000,
        gate_enabled: bool = True,
        gate_threshold: float = -35,
        output_gain: float = 0,
        compressor_enabled: bool = True,
        compressor_threshold: float = -18,
        compressor_ratio: float = 3,
        gate_ratio: float = 3,
        gate_attack: float = 1,
        gate_release: float = 150,
        limiter_enabled: bool = True,
        limiter_threshold: float = -2,
    ):
        """Carrega o plugin (se necessário) e abre o AudioStream."""
        self.load_plugin()
        self.update_filters(gate_enabled, gate_threshold, output_gain, compressor_enabled, compressor_threshold, compressor_ratio, gate_ratio, gate_attack, gate_release, limiter_enabled, limiter_threshold)

        self.stream = AudioStream(
            input_device_name=input_device_name,
            output_device_name=output_device_name,
            buffer_size=buffer_size,
            num_input_channels=num_input_channels,
            num_output_channels=num_output_channels,
            sample_rate=sample_rate,
        )
        # Abre o stream manualmente (equivalente ao "with AudioStream(...) as stream")
        self.stream.__enter__()
        self.stream.plugins = self.board
        self._running = True

    def update_filters(self, gate_enabled, gate_threshold, output_gain, compressor_enabled, compressor_threshold, compressor_ratio, gate_ratio, gate_attack, gate_release, limiter_enabled, limiter_threshold):
        board = Pedalboard([self.board[0]])
        if gate_enabled:
            board.append(NoiseGate(threshold_db=gate_threshold, ratio=gate_ratio, attack_ms=gate_attack, release_ms=gate_release))
        if compressor_enabled:
            board.append(Compressor(threshold_db=compressor_threshold, ratio=compressor_ratio, attack_ms=2, release_ms=100))
        board.append(Gain(gain_db=output_gain))
        if limiter_enabled:
            board.append(Limiter(threshold_db=limiter_threshold, release_ms=100))

        if self.is_running():
            self.stream.plugins = board
        self.board = board

    def stop(self):
        """Fecha o stream de áudio, se estiver aberto."""
        self._running = False
        if self.stream is not None:
            try:
                self.stream.__exit__(None, None, None)
            except Exception:
                pass
            finally:
                self.stream = None

    def is_running(self) -> bool:
        return self._running
