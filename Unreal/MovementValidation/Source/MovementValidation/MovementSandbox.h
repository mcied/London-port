#pragma once

#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "MovementSandbox.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;

UCLASS()
class AMovementSandboxPawn : public ACharacter
{
    GENERATED_BODY()

public:
    AMovementSandboxPawn();
    void SetupPlayerInputComponent(UInputComponent* PlayerBindings) override;

private:
    void MoveForward(float Axis);
    void MoveRight(float Axis);
    void ResetToStart();

    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Marker;
    UPROPERTY()
    TObjectPtr<USpringArmComponent> ViewArm;
    UPROPERTY()
    TObjectPtr<UCameraComponent> View;
};

UCLASS()
class AMovementSandboxHud : public AHUD
{
    GENERATED_BODY()

public:
    void DrawHUD() override;
};

UCLASS()
class AMovementSandboxMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    AMovementSandboxMode();
    void StartPlay() override;
    AActor* ChoosePlayerStart_Implementation(AController* Player) override;

private:
    void StartControlSmoke();
    void CheckWallAndReverse();
    void CheckReverseAndRelease();
    void SampleReleasedPosition();
    void CheckReleaseAndLook();
    void CheckReset();
    void StepGamepadSmoke();
    const APawn* FindGamepadSmokePawn() const;
    void CheckGamepadStrafe();
    void CheckGamepadBypass();
    void SampleGamepadRelease();
    void CheckGamepadRelease();

    FTimerHandle GamepadStepTimer;
    FVector2D GamepadStick = FVector2D::ZeroVector;
    FVector GamepadReleasedPosition = FVector::ZeroVector;
    double ReleasedX = 0.0;
};
