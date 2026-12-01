using UnrealBuildTool;
public class GetawaySourceAttachments : ModuleRules
{
    public GetawaySourceAttachments(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        FPSemantics=FPSemanticsMode.Precise;
        bUseUnity=false;
        PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine"});
    }
}
