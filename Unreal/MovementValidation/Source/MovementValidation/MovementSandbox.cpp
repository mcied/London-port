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
    GetWorldTimerManager().SetTimer(Timer, this, &AMovementSandboxMode::CheckWallAndReset, 1.6f, false);
}

void AMovementSandboxMode::CheckWallAndReset()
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
    if (!FMath::IsNearlyEqual(Position.X, StartLocation.X, 1.0) || FMath::Abs(Position.Y) > 1.0)
    {
        UE_LOG(LogTemp, Error, TEXT("MovementSandbox smoke: reset failed at %s"), *Position.ToString());
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("MovementSandbox smoke: reset X=%.3f; passed"), Position.X);
}
