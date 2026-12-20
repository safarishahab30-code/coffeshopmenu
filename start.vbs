Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\cafemenu"
WshShell.Run "python manage.py runserver 127.0.0.1:8000", 0, False
WScript.Sleep 3000
WshShell.Run "http://127.0.0.1:8000/"
