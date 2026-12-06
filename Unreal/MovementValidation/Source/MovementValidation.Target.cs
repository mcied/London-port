using UnrealBuildTool;

public class MovementValidationTarget : TargetRules
{
    public MovementValidationTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("MovementValidation");
    }
}
