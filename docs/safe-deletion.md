# Safe deletion policy

Standing instruction from the project owner, 2026-10-27.

## Rule

Nothing is deleted permanently. Anything removed goes to the **Windows
Recycle Bin**, so it can be recovered.

## Prohibited

- `Remove-Item -Recurse -Force` on project data. `-Force` bypasses the Recycle
  Bin and was the exact command that destroyed this workspace.
- `[System.IO.Directory]::Delete(path, $true)`, `rd /s /q`, `del /f /q`,
  `git clean -xfd`, or any tool flag that skips the bin.
- Overwriting a file that has not been read in this session.

## Required

Use `tools/recycle.ps1`:

```powershell
# preview, changes nothing
.\tools\recycle.ps1 -Path 'C:\some\folder' -WhatIf

# actually recycle
.\tools\recycle.ps1 -Path 'C:\some\folder'
```

The script resolves each path, refuses to run without `-Path`, and sends files
and directories to the bin via `Microsoft.VisualBasic.FileIO.FileSystem`.
`-WhatIf` prints what would move and touches nothing.

## Recovery

```powershell
# list what is currently in the bin (name, original location, deletion time)
$shell = New-Object -ComObject Shell.Application
$bin = $shell.Namespace(10)
$bin.Items() | ForEach-Object {
    [pscustomobject]@{
        Name     = $_.Name
        Original = $bin.GetDetailsOf($_, 1)
        Deleted  = $bin.GetDetailsOf($_, 2)
    }
}

# restore everything
$bin.Items() | ForEach-Object { $bin.InvokeVerb('undelete') }
```

## Honest limitations

The bin is not a guarantee. These cases still lose data:

| Case | Why |
|---|---|
| Non-fixed drives (USB, network shares) | Windows has no bin there by default |
| Items larger than the bin quota | Windows warns, then deletes permanently if confirmed |
| `Shift+Delete` / any `-Force`-style API | Explicitly skips the bin |
| The bin being emptied | Including by cleanup tools |

So the policy reduces the blast radius; it does not replace version control.
Assumption **F2** in `planning-assumptions.md` (that the project was under
version control) was falsified by the 2026 incident: there was no repo and no
remote. A local git repository is still the correct fix, and is still outstanding.

## Incident of record

`Remove-Item 'C:\Users\istra\Documents\claude_ps' -Recurse -Force` wiped the
workspace. `-Force` bypassed the bin, the drive is a TRIM-enabled NVMe SSD, and
no shadow copies were verified. Recovery was a manual rebuild from the session
record, not an undelete. This policy exists so that a repeat of that command is
impossible to run by accident and survivable if it were.
