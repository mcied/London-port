using UnrealBuildTool;

public class MovementValidationEditorTarget : TargetRules
{
    public MovementValidationEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("MovementValidation");
    }
}
