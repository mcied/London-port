#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GetawaySourceSkinLibrary.generated.h"

class UDynamicMesh;

/** Authored reconstruction of a separately verified source arithmetic slice. */
UCLASS()
class GETAWAYSOURCESKIN_API UGetawaySourceSkinLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Source integer positions, unnormalized packed weights, four row-vector palette rows per bone.
     * DisplayScale and Y/Z swap are supplied inspection conventions, not recovered world units.
     * Returns false before changing mesh when input extents/indices/results are invalid.
     */
    UFUNCTION(BlueprintCallable, Category="Getaway|Source Inspection")
    static bool SkinAndWriteSourceBody(
        UDynamicMesh* TargetMesh,
        const TArray<FVector>& SourcePositions,
        const TArray<double>& SourceWeights,
        const TArray<int32>& SourceJoints,
        const TArray<int32>& InfluenceCounts,
        const TArray<FVector4>& PaletteRows,
        double DisplayScale,
        TArray<FVector4>& HomogeneousVertices,
        TArray<FVector>& DisplayPositions,
        double& UpdateMilliseconds,
        FString& Failure);
};
