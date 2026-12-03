"""Inspect extracted read modules with serial hardware replaced by a rejecting stub."""
import sys, types, pathlib, inspect, json
ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'extracted'))

def audit(event, args):
    if event.startswith(('socket.', 'subprocess.', 'os.system', 'ctypes.dlopen')):
        raise RuntimeError('Offline analysis blocked: ' + event)
    if event == 'open' and isinstance(args[0], str) and args[0].upper().startswith(('COM', '\\\\.\\', '\\\\?\\')):
        raise RuntimeError('Device access forbidden')
sys.addaudithook(audit)
serial = types.ModuleType('serial')
serial.__path__ = []
serial.EIGHTBITS = 8; serial.PARITY_EVEN = 'E'; serial.PARITY_NONE = 'N'
serial.STOPBITS_TWO = 2; serial.STOPBITS_ONE = 1
serial.SerialException = OSError; serial.SerialTimeoutException = TimeoutError
def no_port(*a, **kw): raise RuntimeError('Hardware serial access forbidden in offline analysis')
serial.Serial = no_port
serial.tools = types.ModuleType('serial.tools'); serial.tools.__path__ = []
serial.tools.list_ports = types.ModuleType('serial.tools.list_ports')
serial.tools.list_ports.comports = lambda: []
sys.modules.update({'serial': serial, 'serial.tools': serial.tools, 'serial.tools.list_ports': serial.tools.list_ports})

if __name__ == '__main__':
    for name in ['read_tuning', 'kline', 'ecu_profiles', 'flasher']:
        try:
            mod = __import__(name)
            print('\nMODULE', name)
            for key, value in vars(mod).items():
                if key.startswith('__'): continue
                if inspect.isclass(value) and getattr(value,'__module__','') == name:
                    print('CLASS', key)
                    for n, v in vars(value).items():
                        if callable(v):
                            try: print(n, inspect.signature(v))
                            except Exception: pass
                elif key.isupper(): print(key, repr(value))
            if name == 'kline':
                instance = mod.KLineInterface()
                print('DEFAULT STATE', repr(vars(instance)))
        except Exception:
            import traceback; traceback.print_exc()
