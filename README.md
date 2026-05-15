# NOXIA ASSISTANT

Desktop chat application for Windows that provides a styled interface to interact with the **Limova AI API**. Built with CustomTkinter, it features secure credential storage, live message streaming, and an integrated log terminal.

---

## Requirements

- Windows 10/11
- Python 3.12
- [`uv`](https://github.com/astral-sh/uv) (recommended) or `pip`

---

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd API_Limova

# Install dependencies
uv sync
```

---

## Configuration

The app reads your Limova API key from (in priority order):

1. **Windows Credential Manager** — set automatically on first launch
2. **`.env` file** at the project root (for local testing without touching Credential Manager)
3. **Environment variable** `LIMOVA_API_KEY`

For quick local testing, create a `.env` file:

```env
LIMOVA_API_KEY=lmv_your_key_here
```

> `.env` is gitignored — never commit it.

---

## Usage

```bash
python main.py
```

On first launch, a setup screen will prompt you to enter your Limova API key (format: `lmv_...`). The key is then stored securely in Windows Credential Manager and won't be asked again.

---

## Build standalone executable

```bash
pip install pyinstaller
pyinstaller --onefile --windowed main.py
```

The executable will be generated in the `dist/` folder.

---

## Tests

```bash
# Run all tests
pytest tests/ -v

# Run a specific test
pytest tests/test_limova_api.py::TestLimovaClient::test_get_conversations -v
```

---

## Project Structure

```text
API_Limova/
├── main.py                  # Entry point
├── config/
│   ├── settings.py          # App settings, theme colors & fonts
│   └── logger.py            # Rotating file logger
├── services/
│   └── limova_client.py     # Limova API HTTP client
├── ui/
│   ├── app.py               # Main window, frame switching
│   ├── setup_frame.py       # API key setup screen
│   └── limova/
│       └── chat_frame.py    # Chat UI with streaming & log panel
├── assets/
│   ├── fonts/               # Montserrat font variants
│   └── img/                 # Logos and icons
└── tests/
    └── test_limova_api.py   # Unit tests (mocked HTTP)
```

---

## Tech Stack

| Layer           | Library                              |
| --------------- | ------------------------------------ |
| GUI             | CustomTkinter                        |
| HTTP            | requests                             |
| Config          | Pydantic Settings                    |
| Credentials     | keyring (Windows Credential Manager) |
| Logging         | Python logging + RotatingFileHandler |
| Testing         | pytest                               |
| Package manager | uv                                   |
