#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/InputComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/FileManager.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementAnalogInputTest, "MovementValidation.Collision.AnalogInput",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementAnalogInputTest::RunTest(const FString& Parameters)
{
    UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
    if (!TestNotNull(TEXT("Scratch world"), World))
    {
        return false;
    }
    ON_SCOPE_EXIT { World->DestroyWorld(false); };

    APlayerController* Controller = World->SpawnActor<APlayerController>();
    APawn* Pawn = World->SpawnActor<APawn>();
    if (!TestNotNull(TEXT("Controller"), Controller) || !TestNotNull(TEXT("Pawn"), Pawn))
    {
        return false;
    }

    UBoxComponent* Root = NewObject<UBoxComponent>(Pawn);
    Pawn->AddInstanceComponent(Root);
    Pawn->SetRootComponent(Root);
    Root->InitBoxExtent(FVector(10.0));
    Root->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Root->RegisterComponent();
    Controller->Possess(Pawn);
    if (!TestTrue(TEXT("Controller possesses movement probe"), Controller->GetPawn() == Pawn))
    {
        return false;
    }

    UPlayerInput* Input = NewObject<UPlayerInput>(Controller);
    UInputComponent* Bindings = NewObject<UInputComponent>(Pawn);
    const FKey Axis = EKeys::Gamepad_LeftX;
    FInputAxisProperties AxisProperties;
    AxisProperties.DeadZone = 0.2f;
    AxisProperties.Sensitivity = 1.0f;
    AxisProperties.Exponent = 1.0f;
    AxisProperties.bInvert = false;
    Input->SetAxisProperties(Axis, AxisProperties);
    Bindings->BindAxisKey(Axis);
    const TArray<UInputComponent*> InputStack{Bindings};

    struct FStep
    {
        float Submitted;
        float Expected;
    };
    constexpr FStep Steps[] = {
        {0.0f, 0.0f}, {0.1f, 0.0f}, {0.5f, 0.375f}, {0.5f, 0.375f},
        {1.0f, 1.0f}, {0.0f, 0.0f}, {-0.1f, 0.0f}, {-0.6f, -0.5f}, {-1.0f, -1.0f}, {0.0f, 0.0f},
    };
    constexpr float DeltaSeconds = 1.0f / 60.0f;
    constexpr double StepDistance = 4.0;
    FString Csv(TEXT("frame,submitted_axis,raw_axis,processed_axis,consumed_axis,before_x_cm,after_x_cm\n"));
    for (int32 Index = 0; Index < UE_ARRAY_COUNT(Steps); ++Index)
    {
        const FStep& Step = Steps[Index];
        const FInputKeyEventArgs Event(nullptr, FInputDeviceId::CreateFromInternalId(0), Axis,
                                       Step.Submitted, DeltaSeconds, 1, 0);
        Input->InputKey(Event);
        Input->ProcessInputStack(InputStack, DeltaSeconds, false);
        const float Raw = Input->GetRawKeyValue(Axis);
        const float Processed = Bindings->GetAxisKeyValue(Axis);
        Pawn->AddMovementInput(FVector::ForwardVector, Processed);
        const FVector Consumed = Pawn->ConsumeMovementInputVector();
        const double Before = Pawn->GetActorLocation().X;
        Pawn->AddActorWorldOffset(Consumed * StepDistance, false);
        const double After = Pawn->GetActorLocation().X;
        const FString Label = FString::Printf(TEXT("Frame %d"), Index + 1);
        TestTrue(Label + TEXT(" receives the raw axis"), FMath::IsNearlyEqual(Raw, Step.Submitted, 1e-6f));
        TestTrue(Label + TEXT(" applies the configured dead zone"),
                 FMath::IsNearlyEqual(Processed, Step.Expected, 1e-6f));
        TestTrue(Label + TEXT(" emits and clears pawn input"),
                 Consumed.Equals(FVector(Step.Expected, 0.0, 0.0), 1e-6) &&
                 Pawn->GetPendingMovementInputVector().IsNearlyZero());
        TestTrue(Label + TEXT(" applies signed movement"),
                 FMath::IsNearlyEqual(After - Before, StepDistance * Step.Expected, 1e-5));
        Csv += FString::Printf(TEXT("%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\n"),
                               Index + 1, Step.Submitted, Raw, Processed, Consumed.X, Before, After);
    }

    if (HasAnyErrors())
    {
        return false;
    }
    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    return TestTrue(TEXT("Write analog input telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(Directory, TEXT("analog_input_telemetry.csv")),
                                                 FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
