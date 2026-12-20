# UE 5.9 Starter Pack: Showcase Project

**Author:** R Leinfellner

An Unreal Engine 5.9 project that holds the [UE 5.9 Starter Pack](https://github.com/RLTeachGit/UE5.9-StarterPack) and shows every asset in it. Walk round a small town to see each mesh in a believable setting, with its name floating above it. Behind the houses, a material gallery shows each material.

**Use this project as the source, and migrate only the assets you need into your own project.** Don't build your game inside this project. More assets will be added over time, and you'll want to update this project without touching your own.

## Getting the project

This repository stores its `.uasset` and `.umap` files with **Git LFS** (Large File Storage). You need both **Git** and **Git LFS** installed. Without LFS you get tiny placeholder files instead of the assets, and Unreal can't open them.

> **Don't use GitHub's "Download ZIP" button.** The ZIP only contains the placeholder files, not the real assets. Clone the repository instead.

### 1. Install Git and Git LFS

**On a Mac**

1. Open **Terminal** (Applications → Utilities → Terminal).
2. If you have [Homebrew](https://brew.sh), run:
   ```bash
   brew install git git-lfs
   ```
   If you don't have Homebrew, run `git --version` first. If Git isn't installed, macOS offers to install the Command Line Developer Tools, which include it. Then download the Git LFS installer for macOS from [git-lfs.com](https://git-lfs.com), unzip it, and run `./install.sh` inside the unzipped folder.

**On a Windows PC**

1. Download and run the installer from [git-scm.com](https://git-scm.com/download/win). **Git for Windows includes Git LFS**: keep the **Git LFS (Large File Support)** box ticked on the components page.
2. Use **Git Bash** (installed with Git) or PowerShell for the commands below.

**Prefer an app?** [GitHub Desktop](https://desktop.github.com) (Mac and Windows) includes Git LFS. Use **File → Clone repository** with the URL below and it downloads the LFS files for you.

### 2. Turn on Git LFS (once per computer)

```bash
git lfs install
```

You should see `Git LFS initialized.` You only need to do this once on each computer.

### 3. Clone the project

```bash
git clone https://github.com/RLTeachGit/UE5.9-RLStarterPackTest.git
cd UE5.9-RLStarterPackTest
```

Cloning downloads the assets too. It's a few hundred MB, so it can take a while.

### 4. Open it

Open `ImportTest.uproject` in **Unreal Engine 5.9** (or newer). The editor opens on the showcase level, `Content/Maps/L_ContextShowcase`.

### Troubleshooting: missing LFS files

**Signs that the LFS files didn't download:**
- Unreal shows an empty or half-empty level, or meshes and materials are missing from the Content Browser.
- The Output Log has errors such as `contains unrecognizable data` or `is not a valid package`.
- `.uasset` files are only about 130 bytes. Opened in a text editor, they start with `version https://git-lfs.github.com/spec/v1`.
- Git says `git: 'lfs' is not a git command`. That means Git LFS isn't installed: go back to step 1.

**Check:** in the project folder, run:
```bash
git lfs ls-files | head
```
A `*` after the ID means the file is downloaded. A `-` means you only have the placeholder.

**Fix:** close Unreal, then in the project folder run:
```bash
git lfs install
git lfs pull
```
`git lfs pull` downloads every real asset in place of its placeholder. Reopen the project when it finishes.

**Other errors:**
- **`This repository is over its data quota`:** GitHub's free LFS download allowance for the repository has run out for the month. Try again later, or ask for a copy another way.
- **`smudge filter lfs failed`** during clone: usually a dropped connection. Run `git lfs pull` in the cloned folder to finish the download.
- **Unreal says the project was made with a different engine version, or assets fail to load with a version error:** you're opening it with an engine older than 5.9. Install UE 5.9 or newer from the Epic Games Launcher.

## Looking round the showcase

Press **Play**, then:

| Key | Action |
|---|---|
| **W A S D** | walk |
| **Mouse** | look |
| **Space** | jump |
| **Esc** | stop playing |

Each asset's name (such as `SM_Food_Burger` or `MI_Brick_Red`) appears above it when you get close, and turns to face you. Use those names to find the asset in the Content Browser.

| Area | What's there |
|---|---|
| Street | cars, street lamps, traffic cones, benches, bins and a dumpster |
| Bedroom, living room, diner, office | furniture, doors, lockers, terminals, signs, food and drink |
| Park | trees, hedges, bushes, rocks, fences, benches, park lamps |
| Warehouse, armory and cell | stairs, crates, barrels, pickups, keys, coins, toy blasters, buttons, dynamite, a prison door |
| Material gallery (behind the houses: walk through an alley) | every material on a sphere, world-aligned surfaces on full-size walls, and the same prop in each of its colours |

Cameras for each area are in the **Cameras** folder in the Outliner. Right-click one and choose **Pilot** to jump the editor view there.

## Copying assets into your own project

Use Unreal's **Migrate** tool. It copies the assets you pick along with everything they need (materials, textures, master materials), and it keeps their folder paths so references don't break.

1. In this project's **Content Browser**, select the assets you want. You can select single meshes, materials or whole folders.
2. Right-click and choose **Asset Actions → Migrate…**
3. Check the list of files. The dependencies are ticked for you.
4. Click **OK**. When asked for a folder, choose the **`Content`** folder of your own project (not a subfolder).

To take the whole pack, migrate the `Content/StudentKit` folder.

**Good to know:**
- **Engine version:** your project must be **UE 5.9 or newer**. Assets saved in 5.9 won't open in older versions.
- **Folders:** don't move or rename the assets in this project. Keep them where they are, so updates line up.
- **Editing:** edit your migrated copies in your own project, not the originals here.
- **Migrating again:** if you migrate something you've already copied, Unreal asks whether to overwrite it. Say **no** to keep any changes you made in your own project.
- **The guide:** the [Starter Pack guide](https://github.com/RLTeachGit/UE5.9-StarterPack/blob/main/StudentKit/README.md) covers sizes, pivots, which way meshes face, assembling doors and lockers, and recolouring.

## Getting new assets

Close Unreal, then in the project folder pull the latest version of this repository:

```bash
git pull
```

With Git LFS installed, `git pull` downloads the new assets too. If anything looks missing afterwards, run `git lfs pull` (see [Troubleshooting](#troubleshooting-missing-lfs-files)).

Then migrate whatever is new into your own project. New assets are also added to the showcase, so walk round to see what's changed.

## What's in this project

| Folder | Contents | Licence |
|---|---|---|
| `Content/StudentKit` | the Starter Pack: meshes, materials, textures | CC BY 4.0 (see below) |
| `Content/Maps/L_ContextShowcase` | the showcase level | CC BY 4.0 |
| `Content/Showcase` | the floating-name materials (built from Unreal's text material) | Unreal Engine EULA |
| `Content/FirstPerson`, `Content/Characters`, `Content/Input` | Epic's First Person template: the player, mannequin and input | Unreal Engine EULA |
| `Tools/build_context_showcase.py` | the Python script that builds the showcase level | CC BY 4.0 |

You don't need the First Person, Characters or Input folders in your project unless you want that player. If you do, it's simpler to add it with **Add → Add Feature or Content Pack → First Person** in your own project.

### Rebuilding the showcase

The showcase level is generated by `Tools/build_context_showcase.py`. After adding assets, run it from a terminal (close the editor first):

```bash
"/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd" "$PWD/ImportTest.uproject" -ExecutePythonScript="$PWD/Tools/build_context_showcase.py" -unattended -nosplash -nosound
```

That path is for macOS. On Windows, use `UnrealEditor-Cmd.exe` from your engine's `Engine/Binaries/Win64` folder.

## Licence

The UE 5.9 Starter Pack and this showcase, by **R Leinfellner**, are licensed under the **[Creative Commons Attribution 4.0 International licence (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)**. The full text is in [`LICENSE`](LICENSE).

You may use, change and share them for anything, including commercial projects and coursework. The one condition is that you give credit, for example in your game's credits or README:

> UE 5.9 Starter Pack by R Leinfellner (https://github.com/RLTeachGit/UE5.9-StarterPack), licensed under CC BY 4.0.

The First Person template content and the floating-name materials listed above belong to Epic Games. They're covered by the [Unreal Engine EULA](https://www.unrealengine.com/eula), not by CC BY 4.0.
