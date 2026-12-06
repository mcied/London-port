#if WITH_DEV_AUTOMATION_TESTS

#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

namespace
{
constexpr double StepSeconds = 1.0 / 60.0;
constexpr double SpeedCmPerSecond = 240.0;
constexpr int32 FrameCount = 48;
const FVector2D Input(1.0, 0.0);

UBoxComponent* CreateBox(AActor& Owner, const FVector& HalfExtent, const FVector& Location,
                        ECollisionChannel Channel)
{
    UBoxComponent* Box = NewObject<UBoxComponent>(&Owner);
    Owner.AddInstanceComponent(Box);
    Owner.SetRootComponent(Box);
    Box->InitBoxExtent(HalfExtent);
    Box->SetWorldLocation(Location);
    Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Box->SetCollisionObjectType(Channel);
    Box->SetCollisionResponseToAllChannels(ECR_Ignore);
    return Box;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementCollisionSequenceTest, "MovementValidation.Collision.Sequence",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementCollisionSequenceTest::RunTest(const FString& Parameters)
{
    UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
    if (!TestNotNull(TEXT("Scratch world"), World))
    {
        return false;
    }
    ON_SCOPE_EXIT
    {
        World->DestroyWorld(false);
    };

    AActor* Wall = World->SpawnActor<AActor>();
    AActor* Gate = World->SpawnActor<AActor>();
    if (!TestNotNull(TEXT("Wall actor"), Wall) || !TestNotNull(TEXT("Gate actor"), Gate))
    {
        return false;
    }

    UBoxComponent* WallBox = CreateBox(*Wall, FVector(5, 60, 50), FVector(100, 0, 50), ECC_WorldStatic);
    WallBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    WallBox->RegisterComponent();

    UBoxComponent* GateBox = CreateBox(*Gate, FVector(10, 40, 50), FVector(90, 175, 50), ECC_WorldDynamic);
    GateBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
    GateBox->RegisterComponent();

    FString Csv(TEXT("scenario,frame,dt_seconds,input_x,input_y,actor_x,actor_y,actor_z,")
                TEXT("collision_x,collision_y,collision_z,blocking_hit,hit_time,gate_overlap\n"));

    const auto RunScenario = [&](const TCHAR* Scenario, double Y, bool ExpectWall)
    {
        APawn* Pawn = World->SpawnActor<APawn>();
        if (!TestNotNull(FString::Printf(TEXT("%s pawn"), Scenario), Pawn))
        {
            return false;
        }

        UBoxComponent* Collision = CreateBox(*Pawn, FVector(18, 18, 35), FVector(0, Y, 50), ECC_Pawn);
        Collision->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        Collision->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Overlap);
        Collision->RegisterComponent();

        bool SawBlock = false;
        bool SawGate = false;
        bool SawGateExit = false;
        const FVector Delta(Input.X * SpeedCmPerSecond * StepSeconds, Input.Y * SpeedCmPerSecond * StepSeconds, 0.0);
        for (int32 Frame = 1; Frame <= FrameCount; ++Frame)
        {
            FHitResult Hit;
            Pawn->SetActorLocation(Pawn->GetActorLocation() + Delta, true, &Hit);
            const FVector ActorPosition = Pawn->GetActorLocation();
            const FVector CollisionPosition = Collision->GetComponentLocation();
            const bool GateOverlapped = GateBox->ComponentOverlapComponent(
                Collision, CollisionPosition, Collision->GetComponentQuat(), FCollisionQueryParams::DefaultQueryParam);
            SawBlock |= Hit.bBlockingHit;
            SawGateExit |= SawGate && !GateOverlapped;
            SawGate |= GateOverlapped;

            Csv += FString::Printf(TEXT("%s,%d,%.9f,%.3f,%.3f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%.6f,%d\n"),
                                   Scenario, Frame, StepSeconds, Input.X, Input.Y,
                                   ActorPosition.X, ActorPosition.Y, ActorPosition.Z,
                                   CollisionPosition.X, CollisionPosition.Y, CollisionPosition.Z,
                                   Hit.bBlockingHit ? 1 : 0, Hit.bBlockingHit ? Hit.Time : 1.0f,
                                   GateOverlapped ? 1 : 0);
        }

        TestEqual(FString::Printf(TEXT("%s blocking sweep"), Scenario), SawBlock, ExpectWall);
        TestEqual(FString::Printf(TEXT("%s gate entry"), Scenario), SawGate, !ExpectWall);
        TestEqual(FString::Printf(TEXT("%s gate exit"), Scenario), SawGateExit, !ExpectWall);
        const double ExpectedX = ExpectWall ? 77.0 : FrameCount * Delta.X;
        TestTrue(FString::Printf(TEXT("%s final X"), Scenario),
                 FMath::IsNearlyEqual(Pawn->GetActorLocation().X, ExpectedX, 1.0));
        return true;
    };

    const bool WallRan = RunScenario(TEXT("wall"), 0.0, true);
    const bool TriggerRan = RunScenario(TEXT("trigger"), 175.0, false);
    if (!WallRan || !TriggerRan || HasAnyErrors())
    {
        return false;
    }

    const FString OutputDirectory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*OutputDirectory, true);
    const FString OutputPath = FPaths::Combine(OutputDirectory, TEXT("telemetry.csv"));
    return TestTrue(TEXT("Write collision telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *OutputPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
