# Build standalone Windows executable: dist\RuneShot.exe
pyinstaller --noconfirm --onefile --windowed `
  --name RuneShot `
  --icon aim_trainer\assets\runeshot.ico `
  --add-data "aim_trainer\assets;aim_trainer\assets" `
  aim_trainer\main.py
