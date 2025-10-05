# Font Directory

This directory contains custom fonts for consistent typography across animations.

## Recommended Fonts

- **Primary text**: CMU Serif (Computer Modern Unicode Serif)
- **Monospace**: CMU Typewriter Text  
- **Math**: LaTeX Computer Modern (handled by MathTex)

## Installation

### Linux (Ubuntu/Debian):
```bash
sudo apt-get install fonts-cmu
```

### macOS:
```bash
brew install --cask font-computer-modern
```

### Manual Installation:
1. Download fonts from CTAN or Google Fonts
2. Place `.ttf` or `.otf` files in this directory
3. Update font paths in `assets.py` if needed

## Usage in Code

Fonts are configured in `assets.py`:
```python
ANIMATION_CONFIG = {
    "text_font": "CMU Serif",
    "mono_font": "CMU Typewriter Text",
}
```

If fonts are not available, Manim will fall back to system defaults.