#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GetawaySourceAttachmentsLibrary.generated.h"
UCLASS()
class GETAWAYSOURCEATTACHMENTS_API UGetawaySourceAttachmentsLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Supplied source world/body context and source-derived quarter-turn matrices; not a live actor dispatcher. */
    UFUNCTION(BlueprintCallable,Category="Getaway|Source Inspection")
    static bool ComputeSourceAttachment(const TArray<FVector4>& Joint,const TArray<FVector4>& Parent,
        const TArray<FVector4>& Reference,FVector BodyScale,FVector PartScale,int32 Part,
        const TArray<FVector4>& BodyGroup,const TArray<FVector4>& PositiveRotation,
        const TArray<FVector4>& NegativeRotation,TArray<FVector4>& ExtraFirst,
        TArray<FVector4>& ExtraSecond,TArray<FVector4>& Group1120,TArray<FVector4>& Group1160,FString& Failure);
    UFUNCTION(BlueprintCallable,Category="Getaway|Source Inspection")
    static bool MultiplySourceMatrices(const TArray<FVector4>& A,const TArray<FVector4>& B,TArray<FVector4>& Result);
    /** On singular input returns false; source partial mutation is explicitly returned via Result in Blueprint. */
    UFUNCTION(BlueprintCallable,Category="Getaway|Source Inspection")
    static bool InvertSourceMatrix(const TArray<FVector4>& Input,TArray<FVector4>& Result);
};
