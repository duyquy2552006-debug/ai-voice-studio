"""Package vscode-voice-studio/ into a standalone zero-dependency .vsix extension."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
EXT_SRC_DIR = BASE_DIR / "vscode-voice-studio"
OUT_VSIX = BASE_DIR / "ai-voice-studio-vscode.vsix"

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension=".json" ContentType="application/json" />
  <Default Extension=".js" ContentType="application/javascript" />
  <Default Extension=".svg" ContentType="image/svg+xml" />
  <Default Extension=".vsixmanifest" ContentType="text/xml" />
</Types>
"""


def build_vsix() -> Path:
    pkg = json.loads((EXT_SRC_DIR / "package.json").read_text(encoding="utf-8"))
    publisher = pkg["publisher"]
    name = pkg["name"]
    version = pkg["version"]
    display_name = pkg["displayName"]
    description = pkg["description"]

    # Store current folder as portable fallback while preferring open workspace/setting at runtime.
    (EXT_SRC_DIR / "studio_root.json").write_text(
        json.dumps({"defaultPath": str(BASE_DIR)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    manifest_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="{name}" Version="{version}" Publisher="{publisher}" />
    <DisplayName>{display_name}</DisplayName>
    <Description xml:space="preserve">{description}</Description>
    <Tags>voice,tts,chat,ai-voice-studio</Tags>
    <Categories>Other</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0" />
      <Property Id="Microsoft.VisualStudio.Code.ExtensionDependencies" Value="" />
    </Properties>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code" />
  </Installation>
  <Dependencies />
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true" />
  </Assets>
</PackageManifest>
"""

    with zipfile.ZipFile(OUT_VSIX, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("extension.vsixmanifest", manifest_xml)
        for file_path in sorted(EXT_SRC_DIR.rglob("*")):
            if file_path.is_file():
                rel = file_path.relative_to(EXT_SRC_DIR).as_posix()
                zf.write(file_path, f"extension/{rel}")

    return OUT_VSIX


if __name__ == "__main__":
    out = build_vsix()
    print(f"Built VSIX: {out} ({out.stat().st_size} bytes)")
