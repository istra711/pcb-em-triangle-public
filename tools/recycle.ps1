<#
.SYNOPSIS
    Send files or directories to the Windows Recycle Bin.

.DESCRIPTION
    Reversible deletion for this project. Nothing is removed permanently:
    every path is handed to Microsoft.VisualBasic.FileIO.FileSystem with
    RecycleOption.SendToRecycleBin, which is the same mechanism the Explorer
    "Delete" command uses.

    Permanent deletion is deliberately not offered. Use -WhatIf to preview.

.PARAMETER Path
    One or more files or directories to recycle.

.EXAMPLE
    .\recycle.ps1 -Path 'C:\work\old_folder' -WhatIf

.EXAMPLE
    .\recycle.ps1 -Path 'C:\work\a.txt','C:\work\b_folder'
#>
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'Medium')]
param(
    [Parameter(Mandatory = $true, ValueFromPipeline = $true)]
    [string[]] $Path
)

begin {
    Add-Type -AssemblyName Microsoft.VisualBasic
}

process {
    foreach ($candidate in $Path) {
        if (-not (Test-Path -LiteralPath $candidate)) {
            Write-Warning "skipping, does not exist: $candidate"
            continue
        }

        $item = Get-Item -LiteralPath $candidate -Force
        $full = $item.FullName

        if (-not $PSCmdlet.ShouldProcess($full, 'Move to Recycle Bin')) {
            continue
        }

        try {
            if ($item.PSIsContainer) {
                [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory(
                    $full,
                    [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
                    [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin,
                    [Microsoft.VisualBasic.FileIO.UICancelOption]::DoNothing)
            }
            else {
                [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile(
                    $full,
                    [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
                    [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin,
                    [Microsoft.VisualBasic.FileIO.UICancelOption]::DoNothing)
            }
            Write-Verbose "recycled: $full"
        }
        catch {
            Write-Error "could not recycle '$full': $($_.Exception.Message)"
        }
    }
}
