#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GetawaySourceNormalsLibrary.generated.h"
class UDynamicMesh;
UCLASS()
class GETAWAYSOURCENORMALS_API UGetawaySourceNormalsLibrary:public UBlueprintFunctionLibrary
{
 GENERATED_BODY()
public:
 UFUNCTION(BlueprintCallable,Category="Getaway|Source Inspection")
 static bool SkinAndWriteSourceNormals(UDynamicMesh* TargetMesh,
  const TArray<FVector>& SourceNormals,const TArray<double>& SourceWeights,
  const TArray<int32>& SourceJoints,const TArray<int32>& InfluenceCounts,
  const TArray<FVector4>& PaletteRows,TArray<FVector>& RawNormals,
  TArray<FVector>& DisplayNormals,FString& Failure);
};
