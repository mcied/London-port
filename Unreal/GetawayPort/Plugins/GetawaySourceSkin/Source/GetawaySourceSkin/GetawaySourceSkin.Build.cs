using UnrealBuildTool;
public class GetawaySourceSkin : ModuleRules
{
    public GetawaySourceSkin(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        FPSemantics = FPSemanticsMode.Precise;
        bUseUnity = false;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "GeometryFramework", "GeometryCore" });
    }
}
