# Сборка ZERO-DAY PROTOCOL под Linux, Windows и macOS

1. Создай репозиторий на GitHub и запушь проект:
   ```bash
   git init && git add . && git commit -m "Release v2.0"
   git remote add origin <URL_ТВОЕГО_РЕПОЗИТОРИЯ> && git push -u origin main
   ```
2. Открой вкладку **Actions** → **Build All Platforms** → нажми **Run workflow**.
3. Через ~3–5 минут скачай готовые установщики из секции **Artifacts**:
   - **Linux:** `ZeroDayProtocol-Linux-Setup.run`
   - **Windows:** `ZeroDayProtocol-Windows-Setup.exe`
   - **macOS:** `ZeroDayProtocol-macOS.dmg`
4. Чтобы автоматически создать GitHub Release со всеми тремя файлами, отправь тег:
   `git tag v2.0 && git push origin v2.0`.
