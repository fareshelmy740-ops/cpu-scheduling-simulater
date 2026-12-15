OS CPU SCHEDULER - WINDOWS DESKTOP BUILD

1) Open this folder in VS Code.
2) Open Terminal in VS Code.
3) Create and activate an environment:
   py -m venv .venv
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
4) Install dependencies:
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python -m pip install pyinstaller
5) Run the desktop app:
   python main.py
6) Run all project tests:
   python -m unittest discover -s tests -v
7) Build the EXE:
   .\build_exe.bat
8) Final executable:
   dist\OSScheduler.exe

The original Colab/Jupyter GUI is retained in os_scheduler/gui.py as source reference.
The Windows desktop app uses Tkinter in main.py, so it does not need Jupyter or a browser.

Input file format (4 values per process after the first count line):
3
1 0 5 2
2 1 3 4
3 2 1 1

Required algorithms for a 7-member team are selected by default:
FCFS, non-preemptive SJF, non-preemptive highest priority, Round Robin,
and Multilevel Queue. Additional implemented algorithms are also available.
