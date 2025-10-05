#!/usr/bin/env python3
"""
Main rendering controller for FDC Animation project.
Handles scene selection, rendering options, and workflow management.

Usage:
    python main.py --scene intro --quality low
    python main.py --scene all --quality high
    python main.py --list-scenes
"""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

# Scene mapping - add new scenes here
SCENES = {
    "intro": "scenes/scene1_introduction",
    "model": "scenes/scene2_model_evaluation",
    "ungauged": "scenes/scene2_ungauged_estimation", 
    "metrics": "scenes/scene3_performance_metrics",
    "conclusion": "scenes/scene4_conclusion",
}

# Quality presets based on functional requirements
QUALITY_PRESETS = {
    "low": ["-pql", "--disable_caching"],           # Quick tests, no caching
    "medium": ["-pqh", "--disable_caching"],        # Previews, no caching  
    "high": ["-p", "-qk"],                          # Final quality, use caching
    "dev": ["-pql", "--disable_caching", "-s"],     # Development mode: lowest quality, no cache, save last frame only
}

def list_scenes():
    """List available scenes."""
    print("Available scenes:")
    for key, module in SCENES.items():
        print(f"  {key:12} -> {module}")

def render_scene(scene_name: str, quality: str = "medium", extra_args: List[str] = None) -> int:
    """
    Render a specific scene with given quality settings.
    
    Args:
        scene_name: Key from SCENES dict or scene module path
        quality: Quality preset (low/medium/high)
        extra_args: Additional manim arguments
    
    Returns:
        Exit code from manim process
    """
    if scene_name in SCENES:
        scene_module = SCENES[scene_name]
    else:
        scene_module = scene_name
    
    # Build manim command
    cmd = ["manim"] + QUALITY_PRESETS[quality]
    
    if extra_args:
        cmd.extend(extra_args)
    
    cmd.append(f"{scene_module}.py")
    
    print(f"Rendering {scene_name} with quality {quality}")
    print(f"Command: {' '.join(cmd)}")
    
    try:
        return subprocess.run(cmd, cwd=Path(__file__).parent).returncode
    except FileNotFoundError:
        print("Error: manim not found. Install with: pip install manim")
        return 1
    except KeyboardInterrupt:
        print("\nRendering interrupted by user")
        return 130

def render_all_scenes(quality: str = "medium", extra_args: List[str] = None) -> int:
    """Render all scenes in sequence."""
    print(f"Rendering all scenes with quality: {quality}")
    
    for scene_name in SCENES:
        print(f"\n{'='*50}")
        print(f"Rendering scene: {scene_name}")
        print('='*50)
        
        exit_code = render_scene(scene_name, quality, extra_args)
        if exit_code != 0:
            print(f"Error rendering {scene_name} (exit code: {exit_code})")
            return exit_code
    
    print(f"\n{'='*50}")
    print("All scenes rendered successfully!")
    print('='*50)
    return 0

def main():
    parser = argparse.ArgumentParser(
        description="FDC Animation Renderer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --scene intro --quality low
  python main.py --scene all --quality high
  python main.py --list-scenes
  python main.py --scene intro --quality medium --extra-args "--write_to_movie --media_dir ./output"
        """
    )
    
    parser.add_argument(
        "--scene", "-s",
        choices=list(SCENES.keys()) + ["all"],
        help="Scene to render (or 'all' for all scenes)"
    )
    
    parser.add_argument(
        "--quality", "-q",
        choices=list(QUALITY_PRESETS.keys()),
        default="medium",
        help="Render quality preset (default: medium)"
    )
    
    parser.add_argument(
        "--list-scenes", "-l",
        action="store_true",
        help="List available scenes and exit"
    )
    
    parser.add_argument(
        "--extra-args",
        nargs="+",
        help="Additional arguments to pass to manim"
    )
    
    args = parser.parse_args()
    
    if args.list_scenes:
        list_scenes()
        return 0
    
    if not args.scene:
        parser.print_help()
        return 1
    
    if args.scene == "all":
        return render_all_scenes(args.quality, args.extra_args)
    else:
        return render_scene(args.scene, args.quality, args.extra_args)

if __name__ == "__main__":
    sys.exit(main())