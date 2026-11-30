from disaster_relief.gui.main_window import main_gui

def main():
    main_gui()

def main_cli():
    from disaster_relief.cli.interfaces import main as cli_main
    cli_main()
