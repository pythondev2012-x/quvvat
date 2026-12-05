$rule = Get-NetFirewallRule -DisplayName 'Quvvat Django 8000' -ErrorAction SilentlyContinue
if ($rule) { 'RULE: ' + $rule.Enabled + ' ' + $rule.Action } else { 'RULE YO''Q' }
