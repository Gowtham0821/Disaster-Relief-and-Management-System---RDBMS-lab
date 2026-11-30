#!/usr/bin/env python3
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from disaster_relief.gui.main_window import main_gui
if __name__=='__main__': main_gui()
