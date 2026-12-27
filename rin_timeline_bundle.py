"""Load one provider per feature using Forge Neo's active extension list."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROVIDERS = {
    'forge-cfg-scheduler': 'cfg_scheduler.py',
    'forge-controlnet-seed-tools': 'controlnet_seed_tools.py',
    'forge-lum-experiment': 'lum_experiment.py',
    'forge-multi-hiresfix': 'multi_hiresfix.py',
    'forge-sigma-reset': 'forge_sigma_reset.py',
}


def standalone(name, active):
    # Match the entry file even when a ZIP install renamed the directory.
    for extension in active:
        path = Path(extension.path).resolve()
        if path != ROOT and (path / 'scripts' / PROVIDERS[name]).is_file():
            return path
    return None


def load_provider(name, namespace):
    from modules import extensions
    external = standalone(name, extensions.active())
    if external:
        print(f'[Timeline] Using standalone {name} at {external}')
        return
    folder = ROOT / 'bundled' / name
    entry = folder / 'scripts' / PROVIDERS[name]
    key = '_rin_timeline_' + entry.stem
    spec = importlib.util.spec_from_file_location(key, entry)
    module = importlib.util.module_from_spec(spec)
    sys.modules[key] = module
    # Neo restores sys.path after each script. Cache the lazy comparison
    # helper while the Lumex directory is still available.
    previous = sys.path
    sys.path = [str(folder), *previous]
    try:
        spec.loader.exec_module(module)
        if name == 'forge-lum-experiment':
            import lumex_compare
    except Exception:
        sys.modules.pop(key, None)
        raise
    finally:
        sys.path = previous
    # Neo discovers Script subclasses in the top-level script's globals.
    # Seed Tools instead patches the integrated ControlNet class on import.
    if hasattr(module, 'Script'):
        namespace['Script'] = module.Script
    print(f'[Timeline] Loaded bundled {name}')
