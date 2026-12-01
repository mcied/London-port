using UnrealBuildTool;
public class GetawaySourceNormals : ModuleRules
{
    public GetawaySourceNormals(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        FPSemantics=FPSemanticsMode.Precise;
        bUseUnity=false;
        PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","GeometryFramework","GeometryCore"});
    }
}
