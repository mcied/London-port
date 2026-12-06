#include "MovementSandbox.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
const FVector StartLocation(-240.0, 0.0, 100.0);
const FName ForwardAxis(TEXT("MovementSandboxForward"));
const FName RightAxis(TEXT("MovementSandboxRight"));

void RegisterSandboxAxes()
{
    static bool bRegistered = false;
    if (bRegistered)
    {
        return;
    }
    bRegistered = true;
    UPlayerInput::AddEngineDefinedAxisMapping({ForwardAxis, EKeys::W, 1.0f});
    UPlayerInput::AddEngineDefinedAxisMapping({ForwardAxis, EKeys::S, -1.0f});
    UPlayerInput::AddEngineDefinedAxisMapping({ForwardAxis, EKeys::Gamepad_LeftY, 1.0f});
    UPlayerInput::AddEngineDefinedAxisMapping({RightAxis, EKeys::D, 1.0f});
    UPlayerInput::AddEngineDefinedAxisMapping({RightAxis, EKeys::A, -1.0f});
    UPlayerInput::AddEngineDefinedAxisMapping({RightAxis, EKeys::Gamepad_LeftX, 1.0f});
}

void SendKey(APlayerController& Controller, const FKey& Key, EInputEvent Type)
{
    Controller.InputKey(FInputKeyEventArgs::CreateSimulated(
        Key, Type, Type == IE_Pressed ? 1.0f : 0.0f, 1, FInputDeviceId::CreateFromInternalId(0)));
}

void SpawnBlock(UWorld& World, UStaticMesh& Mesh, const FVector& Center, const FVector& HalfExtent)
{
    AActor* Block = World.SpawnActor<AActor>();
    if (!Block)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox: could not spawn a block"));
        return;
    }
    UBoxComponent* Bounds = NewObject<UBoxComponent>(Block);
    Block->AddInstanceComponent(Bounds);
    Block->SetRootComponent(Bounds);
    Bounds->SetBoxExtent(HalfExtent);
    Bounds->SetWorldLocation(Center);
    Bounds->SetCollisionProfileName(TEXT("BlockAll"));
    Bounds->RegisterComponent();

    UStaticMeshComponent* Visual = NewObject<UStaticMeshComponent>(Block);
    Block->AddInstanceComponent(Visual);
    Visual->SetupAttachment(Bounds);
    Visual->SetStaticMesh(&Mesh);
    Visual->SetRelativeScale3D(HalfExtent / 50.0);
    Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Visual->RegisterComponent();
}

void SpawnLight(UWorld& World, const FRotator& Direction, float Intensity, bool bCastShadows)
{
    ADirectionalLight* Light = World.SpawnActor<ADirectionalLight>(FVector(0.0, 0.0, 450.0), Direction);
    if (Light)
    {
        ULightComponent* Component = Light->GetLightComponent();
        Component->SetMobility(EComponentMobility::Movable);
        Component->SetIntensity(Intensity);
        Component->SetCastShadows(bCastShadows);
    }
}
}

AMovementSandboxPawn::AMovementSandboxPawn()
{
    GetCapsuleComponent()->InitCapsuleSize(34.0f, 88.0f);
    GetCharacterMovement()->MaxWalkSpeed = 280.0f;
    GetCharacterMovement()->bOrientRotationToMovement = false;
    bUseControllerRotationYaw = false;

    Marker = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Marker"));
    Marker->SetupAttachment(GetCapsuleComponent());
    Marker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Marker->SetRelativeScale3D(FVector(0.55, 0.55, 1.25));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (Cube.Succeeded())
    {
        Marker->SetStaticMesh(Cube.Object);
    }

    ViewArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ViewArm"));
    ViewArm->SetupAttachment(GetCapsuleComponent());
    ViewArm->SetRelativeLocation(FVector(0.0, 0.0, 65.0));
    ViewArm->TargetArmLength = 320.0f;
    ViewArm->bUsePawnControlRotation = true;
    View = CreateDefaultSubobject<UCameraComponent>(TEXT("View"));
    View->SetupAttachment(ViewArm, USpringArmComponent::SocketName);
}

void AMovementSandboxPawn::SetupPlayerInputComponent(UInputComponent* PlayerBindings)
{
    Super::SetupPlayerInputComponent(PlayerBindings);
    RegisterSandboxAxes();
    PlayerBindings->BindAxis(ForwardAxis, this, &AMovementSandboxPawn::MoveForward);
    PlayerBindings->BindAxis(RightAxis, this, &AMovementSandboxPawn::MoveRight);
    PlayerBindings->BindAxisKey(EKeys::MouseX, static_cast<APawn*>(this), &APawn::AddControllerYawInput);
    PlayerBindings->BindAxisKey(EKeys::MouseY, static_cast<APawn*>(this), &APawn::AddControllerPitchInput);
    PlayerBindings->BindKey(EKeys::R, IE_Pressed, this, &AMovementSandboxPawn::ResetToStart);
}

void AMovementSandboxPawn::MoveForward(float Axis)
{
    const FRotator Heading(0.0, GetControlRotation().Yaw, 0.0);
    AddMovementInput(Heading.Vector(), Axis);
}

void AMovementSandboxPawn::MoveRight(float Axis)
{
    const FRotator Right(0.0, GetControlRotation().Yaw + 90.0, 0.0);
    AddMovementInput(Right.Vector(), Axis);
}

void AMovementSandboxPawn::ResetToStart()
{
    SetActorLocationAndRotation(StartLocation, FRotator::ZeroRotator, false, nullptr, ETeleportType::ResetPhysics);
    GetCharacterMovement()->StopMovementImmediately();
    if (AController* OwnerController = GetController())
    {
        OwnerController->SetControlRotation(FRotator(-12.0, 0.0, 0.0));
    }
}

void AMovementSandboxHud::DrawHUD()
{
    Super::DrawHUD();
    DrawText(TEXT("WASD / left stick  Move     Mouse  Look     R  Reset"),
             FLinearColor::White, 24.0f, 24.0f, GEngine->GetSmallFont(), 1.35f);
}

AMovementSandboxMode::AMovementSandboxMode()
{
    DefaultPawnClass = AMovementSandboxPawn::StaticClass();
    HUDClass = AMovementSandboxHud::StaticClass();
}

AActor* AMovementSandboxMode::ChoosePlayerStart_Implementation(AController* Player)
{
    return GetWorld()->SpawnActor<APlayerStart>(StartLocation, FRotator(-12.0, 0.0, 0.0));
}

void AMovementSandboxMode::StartPlay()
{
    UWorld& World = *GetWorld();
    UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (Cube)
    {
        SpawnBlock(World, *Cube, FVector(0.0, 0.0, -20.0), FVector(540.0, 380.0, 20.0));
        SpawnBlock(World, *Cube, FVector(65.0, 0.0, 70.0), FVector(22.0, 105.0, 70.0));
        SpawnBlock(World, *Cube, FVector(320.0, 185.0, 45.0), FVector(100.0, 24.0, 45.0));
        SpawnBlock(World, *Cube, FVector(-410.0, -245.0, 35.0), FVector(45.0, 45.0, 35.0));
        SpawnBlock(World, *Cube, FVector(525.0, 0.0, 50.0), FVector(15.0, 380.0, 50.0));
        SpawnBlock(World, *Cube, FVector(-525.0, 0.0, 50.0), FVector(15.0, 380.0, 50.0));
        SpawnBlock(World, *Cube, FVector(0.0, 365.0, 50.0), FVector(515.0, 15.0, 50.0));
        SpawnBlock(World, *Cube, FVector(0.0, -365.0, 50.0), FVector(515.0, 15.0, 50.0));
    }
    else
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox: required engine cube is missing"));
    }

    SpawnLight(World, FRotator(-45.0, -30.0, 0.0), 4.0f, true);
    SpawnLight(World, FRotator(-25.0, 150.0, 0.0), 1.4f, false);
    Super::StartPlay();
    UE_LOG(LogTemp, Display, TEXT("MovementSandbox: ready, scene geometry=%d"), Cube ? 8 : 0);
    if (FParse::Param(FCommandLine::Get(), TEXT("MovementSandboxSmoke")))
    {
        GetWorldTimerManager().SetTimerForNextTick(this, &AMovementSandboxMode::StartControlSmoke);
    }
    else if (FParse::Param(FCommandLine::Get(), TEXT("MovementSandboxGamepadSmoke")))
    {
        GamepadStick = FVector2D(0.8, 0.0);
        GamepadStepTimer = GetWorldTimerManager().SetTimerForNextTick(this, &AMovementSandboxMode::StepGamepadSmoke);
        FTimerHandle Timer;
        GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckGamepadStrafe, 1.0f, false);
    }
}

void AMovementSandboxMode::StartControlSmoke()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (!Controller || !Controller->GetPawn())
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: no possessed pawn"));
        return;
    }
    Controller->SetControlRotation(FRotator(-12.0, 0.0, 0.0));
    SendKey(*Controller, EKeys::W, IE_Pressed);
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckWallAndReverse, 1.6f, false);
}

void AMovementSandboxMode::CheckWallAndReverse()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (!Controller || !Controller->GetPawn())
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: pawn missing at wall"));
        return;
    }
    SendKey(*Controller, EKeys::W, IE_Released);
    const FVector Position = Controller->GetPawn()->GetActorLocation();
    if (FMath::Abs(Position.Y) > 1.0 || !FMath::IsNearlyEqual(Position.X, 9.0, 2.0))
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: expected wall contact, got %s"), *Position.ToString());
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("MovementSandbox smoke: wall contact X=%.3f"), Position.X);
    SendKey(*Controller, EKeys::S, IE_Pressed);
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckReverseAndRelease, 0.6f, false);
}

void AMovementSandboxMode::CheckReverseAndRelease()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (!Controller || !Controller->GetPawn())
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: pawn missing after reverse input"));
        return;
    }
    SendKey(*Controller, EKeys::S, IE_Released);
    const FVector Position = Controller->GetPawn()->GetActorLocation();
    if (Position.X > -40.0 || FMath::Abs(Position.Y) > 1.0)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: failed to back away from wall, got %s"), *Position.ToString());
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("MovementSandbox smoke: reverse X=%.3f"), Position.X);
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::SampleReleasedPosition, 0.35f, false);
}

void AMovementSandboxMode::SampleReleasedPosition()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (!Controller || !Controller->GetPawn())
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: pawn missing after release"));
        return;
    }
    ReleasedX = Controller->GetPawn()->GetActorLocation().X;
    Controller->InputKey(FInputKeyEventArgs::CreateSimulated(
        EKeys::MouseX, IE_Axis, 24.0f, 1, FInputDeviceId::CreateFromInternalId(0)));
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckReleaseAndLook, 0.25f, false);
}

void AMovementSandboxMode::CheckReleaseAndLook()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (!Controller || !Controller->GetPawn())
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: pawn missing after look input"));
        return;
    }
    const double X = Controller->GetPawn()->GetActorLocation().X;
    FVector CameraPosition;
    FRotator CameraRotation;
    Controller->GetPlayerViewPoint(CameraPosition, CameraRotation);
    const double CameraYaw = FRotator::NormalizeAxis(CameraRotation.Yaw);
    if (!FMath::IsNearlyEqual(X, ReleasedX, 1.0) || CameraYaw <= 0.1)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: release or camera failed, X=%.3f settled=%.3f yaw=%.3f"),
               X, ReleasedX, CameraYaw);
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("MovementSandbox smoke: stationary X=%.3f; camera yaw=%.3f"), X, CameraYaw);
    SendKey(*Controller, EKeys::R, IE_Pressed);
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckReset, 0.3f, false);
}

void AMovementSandboxMode::CheckReset()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (!Controller || !Controller->GetPawn())
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: pawn missing at reset"));
        return;
    }
    SendKey(*Controller, EKeys::R, IE_Released);
    const FVector Position = Controller->GetPawn()->GetActorLocation();
    if (!FMath::IsNearlyEqual(Position.X, StartLocation.X, 1.0) || FMath::Abs(Position.Y) > 1.0 ||
        FMath::Abs(FRotator::NormalizeAxis(Controller->GetControlRotation().Yaw)) > 0.1)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: reset failed at %s"), *Position.ToString());
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("MovementSandbox smoke: reset X=%.3f; passed"), Position.X);
}

void AMovementSandboxMode::StepGamepadSmoke()
{
    APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    if (Controller)
    {
        const FInputDeviceId Device = FInputDeviceId::CreateFromInternalId(0);
        Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Gamepad_LeftX, IE_Axis, GamepadStick.X, 1, Device));
        Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Gamepad_LeftY, IE_Axis, GamepadStick.Y, 1, Device));
    }

    GamepadStepTimer = GetWorldTimerManager().SetTimerForNextTick(this, &AMovementSandboxMode::StepGamepadSmoke);
}

const APawn* AMovementSandboxMode::FindGamepadSmokePawn() const
{
    const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
    const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
    if (!Pawn)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox gamepad smoke: no possessed pawn"));
    }
    return Pawn;
}

void AMovementSandboxMode::CheckGamepadStrafe()
{
    const APawn* Pawn = FindGamepadSmokePawn();
    if (!Pawn)
    {
        return;
    }
    const FVector Position = Pawn->GetActorLocation();
    // The central barrier extends to Y=105 and the pawn radius is 34.
    if (!FMath::IsNearlyEqual(Position.X, StartLocation.X, 2.0) || Position.Y < 145.0 || Position.Y > 250.0)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox gamepad smoke: strafe failed, got %s"), *Position.ToString());
        return;
    }

    UE_LOG(LogTemp, Display, TEXT("MovementSandbox gamepad smoke: strafe X=%.3f Y=%.3f"), Position.X, Position.Y);
    GamepadStick = FVector2D(0.0, 1.0);
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckGamepadBypass, 1.45f, false);
}

void AMovementSandboxMode::CheckGamepadBypass()
{
    const APawn* Pawn = FindGamepadSmokePawn();
    if (!Pawn)
    {
        return;
    }
    const FVector Position = Pawn->GetActorLocation();
    // A center path blocks near X=9. X>125 places the whole pawn beyond the barrier.
    if (Position.X < 125.0 || Position.Y < 145.0 || Position.Y > 290.0)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox gamepad smoke: bypass failed, got %s"), *Position.ToString());
        return;
    }

    UE_LOG(LogTemp, Display, TEXT("MovementSandbox gamepad smoke: bypass X=%.3f Y=%.3f"), Position.X, Position.Y);
    GamepadStick = FVector2D::ZeroVector;
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::SampleGamepadRelease, 0.35f, false);
}

void AMovementSandboxMode::SampleGamepadRelease()
{
    const APawn* Pawn = FindGamepadSmokePawn();
    if (!Pawn)
    {
        return;
    }
    GamepadReleasedPosition = Pawn->GetActorLocation();
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckGamepadRelease, 0.3f, false);
}

void AMovementSandboxMode::CheckGamepadRelease()
{
    GetWorldTimerManager().ClearTimer(GamepadStepTimer);
    const APawn* Pawn = FindGamepadSmokePawn();
    if (!Pawn)
    {
        return;
    }
    const FVector Position = Pawn->GetActorLocation();
    if (!Position.Equals(GamepadReleasedPosition, 1.0))
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox gamepad smoke: release drift, got %s"), *Position.ToString());
        return;
    }

    UE_LOG(LogTemp, Display, TEXT("MovementSandbox gamepad smoke: stationary X=%.3f Y=%.3f; passed"), Position.X, Position.Y);
}
