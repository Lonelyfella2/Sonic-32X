@ECHO OFF

REM // Convenience batch script to build the ROM and open it in the default emulator if compilation succeeds.
REM // Requires ".32x" files to be associated with an emulator.

call build.bat

if exist s1purish.32x (
    start "" s1purish.32x
)