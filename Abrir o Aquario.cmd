@echo off
rem Abre o aquario com um Python que tenha o Tk 8.6, bem mais leve no Windows que o Tk 9 (Python 3.14).
rem Deixe este arquivo na mesma pasta do aquario.pyw.
setlocal
for %%v in (13 12 11 10 9 8) do (
  for %%p in ("%LocalAppData%\Programs\Python\Python3%%v" "%LocalAppData%\Python\pythoncore-3.%%v-64" "%ProgramFiles%\Python3%%v") do (
    if exist "%%~p\DLLs\tk86t.dll" if exist "%%~p\pythonw.exe" (
      start "" "%%~p\pythonw.exe" "%~dp0aquario.pyw" %*
      exit /b
    )
  )
)
rem nenhum encontrado: abre com o Python padrao do Windows
start "" "%~dp0aquario.pyw" %*
