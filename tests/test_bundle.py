"""Exercise all five real entry points with a simulated Forge startup."""
import runpy
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

from rin_timeline_bundle import ROOT, PROVIDERS


class Bundle(unittest.TestCase):
    def test_standalones_win_individually(self):
        for name, script in PROVIDERS.items():
            ext = NS(path=ROOT / 'bundled' / name)
            forge = NS(extensions=NS(active=lambda: [ext]))
            with patch.dict(sys.modules, {'modules': forge}):
                result = runpy.run_path(str(ROOT / 'scripts' / ('timeline_' + script)))
                self.assertNotIn('Script', result)

    def test_clean_install(self):
        class Network:
            def __init__(self, name):
                self.name = name

        class Script:
            pass

        registry = {}
        control = type('ControlNetForForgeOfficial', (), {k: MagicMock() for k in (
            'ui', 'get_enabled_units', 'process', 'get_input_data',
            'process_unit_after_click_generate', 'process_unit_before_every_sampling')})
        forge = MagicMock()
        forge.extensions.active.return_value = [NS(path=ROOT)]
        forge.scripts.Script = Script
        forge.scripts.scripts_data = [NS(script_class=control)]
        forge.extra_networks.ExtraNetwork = Network
        forge.extra_networks.extra_network_registry = registry
        forge.extra_networks.register_extra_network.side_effect = lambda n: registry.update({n.name:n})
        mocks = {k:MagicMock() for k in (
            'torch', 'torch.nn', 'torch.nn.functional', 'gradio', 'numpy', 'PIL',
            'modules.processing_scripts.seed', 'modules.ui_components',
            'lib_controlnet', 'lib_controlnet.controlnet_ui.controlnet_ui_group',
            'lib_controlnet.utils', 'modules_forge.utils')}
        mocks['modules'] = forge
        original = forge.processing.process_images = lambda p: p
        with patch.dict(sys.modules, mocks):
            before = sys.path[:]
            for name, script in PROVIDERS.items():
                ns = runpy.run_path(str(ROOT / 'scripts' / ('timeline_' + script)))
                if name != 'forge-controlnet-seed-tools':
                    self.assertTrue(issubclass(ns['Script'], Script))
                self.assertEqual(sys.path, before)
            self.assertTrue(control._seedtools_patched)
            self.assertTrue({'lumex','lumrange','cfg','hrcfg'} <= registry.keys())
            self.assertTrue(forge.processing.process_images._rin_multi_hiresfix)
            forge.script_callbacks.on_script_unloaded.call_args.args[0]()
            self.assertIs(forge.processing.process_images, original)
