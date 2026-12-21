namespace ElbaWorld.ControlCenter.Services.Presentation;
public sealed record PresentedStatus(string Text,string AccessibleName,string Severity,bool EnablesCommands);
public static class StatusPresentationPolicy
{
    public static PresentedStatus Present(string status) => status switch
    {
        "IDLE" => new("IDLE","Load state idle","INFORMATION",false),
        "LOADING" => new("LOADING","Load state loading","INFORMATION",false),
        "READY" or "CURRENT" => new(status,$"Status {status}; inspect subject, source and authority details","INFORMATION",false),
        "EMPTY" => new("EMPTY","Valid query returned no results","INFORMATION",false),
        "ALLOW" => new("ALLOW","Permission decision ALLOW","INFORMATION",true),
        "UNKNOWN" => new("UNKNOWN","Status unknown","WARNING",false),
        "PARTIAL" => new("PARTIAL","Status partial","WARNING",false),
        "STALE" => new("STALE","Status stale","WARNING",false),
        "RESTRICTED" => new("RESTRICTED","Data restricted","WARNING",false),
        "NOT_APPLICABLE" => new("NOT APPLICABLE","Status not applicable","INFORMATION",false),
        "ERROR" => new("ERROR","Load state error","ERROR",false),
        _ => new(status,$"Status {status}","ERROR",false)
    };
}
