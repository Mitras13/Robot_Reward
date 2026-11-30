param(
    [ValidateSet('Read','Save')][string]$Mode='Read',
    [Parameter(Mandatory=$true)][string]$ExpectedRoot,
    [ValidateRange(1,12)][int]$IntervalHours=1,
    [ValidateRange(0,23)][int]$StartHour=8,
    [ValidateRange(1,24)][int]$EndHour=22,
    [ValidateSet(0,1)][int]$EnabledValue=1
)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$task=Get-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\'
if ($Mode -eq 'Save') {
    if ($EndHour -le $StartHour -or $IntervalHours -gt ($EndHour-$StartHour)) { throw 'Invalid daily window' }
    if ($task.Actions.Count -ne 1) { throw 'Unexpected task actions' }
    $action=$task.Actions[0]
    if ($action.Arguments.Trim() -ne '-m adcost_bot run' -or
        [IO.Path]::GetFullPath($action.WorkingDirectory).TrimEnd('\') -ne [IO.Path]::GetFullPath($ExpectedRoot).TrimEnd('\')) {
        throw 'Task does not match the configured AdCost project'
    }
    $startAt=[DateTime]::Today.AddHours($StartHour)
    $trigger=New-ScheduledTaskTrigger -Daily -At $startAt
    $repeat=New-ScheduledTaskTrigger -Once -At $startAt -RepetitionInterval (New-TimeSpan -Hours $IntervalHours) -RepetitionDuration (New-TimeSpan -Hours ($EndHour-$StartHour))
    $trigger.Repetition=$repeat.Repetition
    $original=Export-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\'
    try {
        Set-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\' -Trigger $trigger | Out-Null
        if ($EnabledValue) { Enable-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\' | Out-Null }
        else { Disable-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\' | Out-Null }
    } catch {
        Register-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\' -Xml $original -Force | Out-Null
        throw
    }
    $task=Get-ScheduledTask -TaskName 'AdCost_Telegram' -TaskPath '\'
}
$info=$task | Get-ScheduledTaskInfo
$trigger=$task.Triggers | Select-Object -First 1
$interval=$null;$start=$null;$end=$null
if ($trigger.StartBoundary) { $start=([DateTime]::Parse($trigger.StartBoundary)).Hour }
if ($trigger.Repetition.Interval) { $interval=[System.Xml.XmlConvert]::ToTimeSpan($trigger.Repetition.Interval).TotalHours }
if ($null -ne $start -and $trigger.Repetition.Duration) { $end=$start+[System.Xml.XmlConvert]::ToTimeSpan($trigger.Repetition.Duration).TotalHours }
$lastTime=if ($info.LastRunTime.Year -ge 2000) { $info.LastRunTime.ToString('s') } else { $null }
$nextTime=if ($task.Settings.Enabled -and $info.NextRunTime.Year -ge 2000) { $info.NextRunTime.ToString('s') } else { $null }
@{state=[string]$task.State;enabled=[bool]$task.Settings.Enabled;interval=$interval;start=$start;end=$end;
  last=$lastTime;next=$nextTime;result=$info.LastTaskResult;
  timezone=[TimeZoneInfo]::Local.Id;multiple_instances=[string]$task.Settings.MultipleInstances} | ConvertTo-Json -Compress
