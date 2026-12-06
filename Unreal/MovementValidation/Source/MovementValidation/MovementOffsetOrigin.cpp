#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementOffsetOriginTest, "MovementValidation.Collision.OffsetOrigin",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementOffsetOriginTest::RunTest(const FString& Parameters)
{
    constexpr double Dt = 1.0 / 60.0;
    constexpr double Step = 4.0;
    constexpr double PlaneX = 70.0;
    constexpr int32 StepCount = 28;
    struct FCase
    {
        const TCHAR* Name;
        double LaneY;
        double ChildOffset;
        int32 ComponentCrossingFrame;
        int32 FirstBlockingFrame;
    };
    const FCase Cases[] = {
        {TEXT("centered"), 0.0, 0.0, 18, INDEX_NONE},
        {TEXT("trailing"), 175.0, -12.0, 21, INDEX_NONE},
        {TEXT("trailing_wall"), 350.0, -12.0, INDEX_NONE, 20},
    };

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
    if (!TestNotNull(TEXT("Wall actor"), Wall))
    {
        return false;
    }
    UBoxComponent* WallBox = NewObject<UBoxComponent>(Wall);
    Wall->AddInstanceComponent(WallBox);
    Wall->SetRootComponent(WallBox);
    WallBox->InitBoxExtent(FVector(5.0, 60.0, 50.0));
    WallBox->SetWorldLocation(FVector(88.0, 350.0, 50.0));
    WallBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    WallBox->SetCollisionObjectType(ECC_WorldStatic);
    WallBox->SetCollisionResponseToAllChannels(ECR_Ignore);
    WallBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    WallBox->RegisterComponent();

    FString Csv(TEXT("scenario,frame,dt_seconds,requested_dx,plane_x,actor_before_x,actor_after_x,")
                TEXT("component_before_x,component_after_x,blocking_hit,hit_time\n"));
    for (const FCase& Case : Cases)
    {
        APawn* Pawn = World->SpawnActor<APawn>();
        if (!TestNotNull(FString::Printf(TEXT("%s pawn"), Case.Name), Pawn))
        {
            return false;
        }
        USceneComponent* Origin = NewObject<USceneComponent>(Pawn);
        Pawn->AddInstanceComponent(Origin);
        Pawn->SetRootComponent(Origin);
        Origin->SetWorldLocation(FVector(0.0, Case.LaneY, 50.0));
        Origin->RegisterComponent();

        UBoxComponent* Child = NewObject<UBoxComponent>(Pawn);
        Pawn->AddInstanceComponent(Child);
        Child->SetupAttachment(Origin);
        Child->SetRelativeLocation(FVector(Case.ChildOffset, 0.0, 0.0));
        Child->InitBoxExtent(FVector(18.0, 18.0, 35.0));
        Child->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Child->SetCollisionObjectType(ECC_Pawn);
        Child->SetCollisionResponseToAllChannels(ECR_Ignore);
        Child->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        Child->RegisterComponent();

        int32 ActorCrossing = INDEX_NONE;
        int32 ChildCrossing = INDEX_NONE;
        int32 Block = INDEX_NONE;
        for (int32 Frame = 1; Frame <= StepCount; ++Frame)
        {
            const FVector ActorBefore = Pawn->GetActorLocation();
            const FVector ChildBefore = Child->GetComponentLocation();
            FHitResult Hit;
            Child->MoveComponent(FVector(Step, 0.0, 0.0), Child->GetComponentQuat(), true, &Hit);
            const FVector ChildSwept = Child->GetComponentLocation();
            {
                // The child already moved. Advance the origin by the accepted sweep without translating the child again.
                FScopedPreventAttachedComponentMove PreserveChildWorldTransform(Child);
                Pawn->SetActorLocation(ActorBefore + (ChildSwept - ChildBefore));
            }
            const FVector ActorAfter = Pawn->GetActorLocation();
            const FVector ChildAfter = Child->GetComponentLocation();
            if (!TestTrue(FString::Printf(TEXT("%s frame %d offset and accepted step"), Case.Name, Frame),
                          ChildAfter.Equals(ChildSwept, 1e-5) &&
                          (ChildAfter - ActorAfter).Equals(FVector(Case.ChildOffset, 0.0, 0.0), 1e-5) &&
                          (ActorAfter - ActorBefore).Equals(ChildAfter - ChildBefore, 1e-5)))
            {
                return false;
            }
            if (ActorCrossing == INDEX_NONE && ActorBefore.X < PlaneX && ActorAfter.X >= PlaneX)
            {
                ActorCrossing = Frame;
            }
            if (ChildCrossing == INDEX_NONE && ChildBefore.X < PlaneX && ChildAfter.X >= PlaneX)
            {
                ChildCrossing = Frame;
            }
            if (Block == INDEX_NONE && Hit.bBlockingHit)
            {
                Block = Frame;
            }

            Csv += FString::Printf(TEXT("%s,%d,%.9f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%.6f\n"),
                                   Case.Name, Frame, Dt, Step, PlaneX, ActorBefore.X, ActorAfter.X,
                                   ChildBefore.X, ChildAfter.X, Hit.bBlockingHit ? 1 : 0,
                                   Hit.bBlockingHit ? Hit.Time : 1.0f);
        }

        TestEqual(FString::Printf(TEXT("%s actor crossing"), Case.Name), ActorCrossing, 18);
        TestEqual(FString::Printf(TEXT("%s component crossing"), Case.Name), ChildCrossing, Case.ComponentCrossingFrame);
        TestEqual(FString::Printf(TEXT("%s first block"), Case.Name), Block, Case.FirstBlockingFrame);
        const double ExpectedX = Case.FirstBlockingFrame == INDEX_NONE ? StepCount * Step + Case.ChildOffset : 65.0;
        TestTrue(FString::Printf(TEXT("%s final component X"), Case.Name),
                 FMath::IsNearlyEqual(Child->GetComponentLocation().X, ExpectedX, 1.0));
    }

    if (HasAnyErrors())
    {
        return false;
    }
    const FString OutputDirectory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*OutputDirectory, true);
    return TestTrue(TEXT("Write offset origin telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(OutputDirectory, TEXT("offset_origin_telemetry.csv")),
                                                  FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
