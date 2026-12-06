#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/InputComponent.h"
#include "CoreGlobals.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "MovementWorldTickProbe.h"

namespace
{
constexpr float DeltaSeconds = 1.0f / 60.0f;
constexpr int32 FrameCount = 30;
constexpr double ContactX = 77.0;

float SubmittedAxis(int32 Frame)
{
    switch (Frame)
    {
        case 1: case 26: return 0.1f;
        case 2: return 0.5f;
        case 23: case 29: return 0.0f;
        case 24: return -1.0f;
        case 25: return -0.6f;
        case 30: return -0.1f;
        default: return 1.0f;
    }
}

class FAnalogSweepSteps : public IAutomationLatentCommand
{
public:
    explicit FAnalogSweepSteps(FAutomationTestBase& InTest) : Test(InTest) {}

    ~FAnalogSweepSteps() override
    {
        if (World)
        {
            if (World->HasBegunPlay())
            {
                World->EndPlay(EEndPlayReason::LevelTransition);
            }
            World->DestroyWorld(false);
            GEngine->DestroyWorldContext(World);
        }
    }

    bool Update() override
    {
        if (LastEngineFrame == GFrameCounter)
        {
            return false;
        }
        LastEngineFrame = GFrameCounter;
        if (!World && !Initialize())
        {
            return true;
        }

        const float Submitted = SubmittedAxis(++Frame);
        const FInputKeyEventArgs Event(nullptr, FInputDeviceId::CreateFromInternalId(0),
                                       EKeys::Gamepad_LeftX, Submitted, DeltaSeconds, 1, 0);
        Input->InputKey(Event);
        Input->ProcessInputStack({Bindings}, DeltaSeconds, false);
        const float Resolved = Bindings->GetAxisKeyValue(EKeys::Gamepad_LeftX);
        Pawn->AddMovementInput(FVector::ForwardVector, Resolved);
        World->Tick(LEVELTICK_All, DeltaSeconds);

        const FMovementWorldTickSample& Sample = Pawn->GetSample();
        const float ExpectedAxis = FMath::Sign(Submitted) * FMath::Max(0.0f, FMath::Abs(Submitted) - 0.2f) / 0.8f;
        const bool ExpectedBlock = Frame == 21 || Frame == 22 || Frame == 28;
        const FString Label = FString::Printf(TEXT("Frame %d"), Frame);
        Test.TestTrue(Label + TEXT(" single native tick receives signed axis"),
                      Sample.Count == Frame && FMath::IsNearlyEqual(Sample.DeltaSeconds, DeltaSeconds, 1e-7f) &&
                      FMath::IsNearlyEqual(Resolved, ExpectedAxis, 1e-6f) &&
                      FMath::IsNearlyEqual(Sample.AppliedAxis, double(ExpectedAxis), 1e-6) &&
                      Pawn->GetPendingMovementInputVector().IsNearlyZero());
        Test.TestEqual(Label + TEXT(" expected hit"), bool(Sample.Hit.bBlockingHit), ExpectedBlock);
        Test.TestTrue(Label + TEXT(" movement matches hit fraction"),
                      FMath::IsNearlyEqual(Sample.AfterX - Sample.BeforeX, 4.0 * ExpectedAxis * Sample.Hit.Time, 1e-5));
        Test.TestTrue(Label + TEXT(" remains outside the wall"),
                      !Sample.Hit.bStartPenetrating && Sample.AfterX <= ContactX + 1e-5);
        if (ExpectedBlock)
        {
            Test.TestTrue(Label + TEXT(" hits the configured wall"),
                          Sample.Hit.GetComponent() == WallBox && Sample.AfterX >= ContactX - 1.0);
        }
        else
        {
            Test.TestEqual(Label + TEXT(" clear step resets hit time"), Sample.Hit.Time, 1.0f);
        }

        Csv += FString::Printf(TEXT("%d,%.6f,%.6f,%.6f,%.9f,%.6f,%.6f,%d,%.6f\n"),
                               Frame, Submitted, Resolved, Sample.AppliedAxis, Sample.DeltaSeconds,
                               Sample.BeforeX, Sample.AfterX, Sample.Hit.bBlockingHit ? 1 : 0, Sample.Hit.Time);
        if (Frame < FrameCount)
        {
            return false;
        }
        if (!Test.HasAnyErrors())
        {
            const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
            IFileManager::Get().MakeDirectory(*Directory, true);
            Test.TestTrue(TEXT("Write analog sweep telemetry"),
                          FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(Directory, TEXT("analog_sweep_telemetry.csv")),
                                                       FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
        }
        return true;
    }

private:
    bool Initialize()
    {
        if (!Test.TestNotNull(TEXT("Engine"), GEngine))
        {
            return false;
        }
        World = UWorld::CreateWorld(EWorldType::Game, false);
        if (!Test.TestNotNull(TEXT("Scratch world"), World))
        {
            return false;
        }
        GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
        AActor* Wall = World->SpawnActor<AActor>();
        APlayerController* Controller = World->SpawnActor<APlayerController>();
        Pawn = World->SpawnActor<AMovementWorldTickProbe>(FVector(0.0, 0.0, 50.0), FRotator::ZeroRotator);
        if (!Test.TestNotNull(TEXT("Wall"), Wall) || !Test.TestNotNull(TEXT("Controller"), Controller)
            || !Test.TestNotNull(TEXT("Probe pawn"), Pawn))
        {
            return false;
        }

        WallBox = NewObject<UBoxComponent>(Wall);
        Wall->AddInstanceComponent(WallBox);
        Wall->SetRootComponent(WallBox);
        WallBox->InitBoxExtent(FVector(5.0, 60.0, 50.0));
        WallBox->SetWorldLocation(FVector(100.0, 0.0, 50.0));
        WallBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        WallBox->SetCollisionObjectType(ECC_WorldStatic);
        WallBox->SetCollisionResponseToAllChannels(ECR_Ignore);
        WallBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
        WallBox->RegisterComponent();

        Controller->Possess(Pawn);
        Pawn->EnableMovementInput();
        Input = NewObject<UPlayerInput>(Controller);
        Bindings = NewObject<UInputComponent>(Pawn);
        FInputAxisProperties AxisProperties;
        AxisProperties.DeadZone = 0.2f;
        AxisProperties.Sensitivity = 1.0f;
        AxisProperties.Exponent = 1.0f;
        AxisProperties.bInvert = false;
        Input->SetAxisProperties(EKeys::Gamepad_LeftX, AxisProperties);
        Bindings->BindAxisKey(EKeys::Gamepad_LeftX);
        World->InitializeActorsForPlay(FURL());
        World->BeginPlay();
        World->GetWorldSettings()->NotifyBeginPlay();
        return Test.TestTrue(TEXT("Possessed probe began play"), Controller->GetPawn() == Pawn && Pawn->HasActorBegunPlay());
    }

    FAutomationTestBase& Test;
    UWorld* World = nullptr;
    AMovementWorldTickProbe* Pawn = nullptr;
    UPlayerInput* Input = nullptr;
    UInputComponent* Bindings = nullptr;
    UBoxComponent* WallBox = nullptr;
    uint64 LastEngineFrame = TNumericLimits<uint64>::Max();
    int32 Frame = 0;
    FString Csv{TEXT("frame,submitted_axis,processed_axis,consumed_axis,tick_dt,before_x_cm,after_x_cm,blocking_hit,hit_time\n")};
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementAnalogSweepTest, "MovementValidation.Collision.AnalogSweep",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementAnalogSweepTest::RunTest(const FString& Parameters)
{
    FAutomationTestFramework::Get().EnqueueLatentCommand(MakeShared<FAnalogSweepSteps>(*this));
    return true;
}

#endif
