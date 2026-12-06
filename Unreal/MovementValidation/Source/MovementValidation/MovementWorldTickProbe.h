#pragma once

#include "Engine/HitResult.h"
#include "GameFramework/Pawn.h"
#include "MovementWorldTickProbe.generated.h"

struct FMovementWorldTickSample
{
    int32 Count = 0;
    float DeltaSeconds = 0.0f;
    double WorldTime = 0.0;
    double BeforeX = 0.0;
    double AfterX = 0.0;
    double AppliedAxis = 1.0;
    FHitResult Hit;
};

UCLASS()
class AMovementWorldTickProbe : public APawn
{
    GENERATED_BODY()

public:
    AMovementWorldTickProbe();
    virtual void Tick(float DeltaSeconds) override;

    const FMovementWorldTickSample& GetSample() const { return Sample; }
    void EnableMovementInput() { bUsesMovementInput = true; }

private:
    FMovementWorldTickSample Sample;
    bool bUsesMovementInput = false;
};
