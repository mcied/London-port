#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementWallReleaseTest, "MovementValidation.Collision.WallRelease",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementWallReleaseTest::RunTest(const FString& Parameters)
{
    constexpr int32 FrameCount = 48;
    constexpr double WallCenterX = 100.0;
    constexpr double WallHalfWidth = 5.0;
    constexpr double PawnHalfWidth = 18.0;
    constexpr double StopX = WallCenterX - WallHalfWidth - PawnHalfWidth;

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
    APawn* Pawn = World->SpawnActor<APawn>();
    if (!TestNotNull(TEXT("Wall actor"), Wall) || !TestNotNull(TEXT("Pawn actor"), Pawn))
    {
        return false;
    }

    const auto AddBox = [](AActor& Owner, const FVector& HalfExtent, const FVector& Center,
                           ECollisionChannel ObjectChannel, ECollisionChannel BlockingChannel)
    {
        UBoxComponent* Box = NewObject<UBoxComponent>(&Owner);
        Owner.AddInstanceComponent(Box);
        Owner.SetRootComponent(Box);
        Box->InitBoxExtent(HalfExtent);
        Box->SetWorldLocation(Center);
        Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Box->SetCollisionObjectType(ObjectChannel);
        Box->SetCollisionResponseToAllChannels(ECR_Ignore);
        Box->SetCollisionResponseToChannel(BlockingChannel, ECR_Block);
        Box->RegisterComponent();
        return Box;
    };
    const UBoxComponent* WallBox = AddBox(*Wall, FVector(WallHalfWidth, 60.0, 50.0),
                                          FVector(WallCenterX, 0.0, 50.0), ECC_WorldStatic, ECC_Pawn);
    AddBox(*Pawn, FVector(PawnHalfWidth, 18.0, 35.0), FVector(0.0, 0.0, 50.0),
           ECC_Pawn, ECC_WorldStatic);

    FString Csv(TEXT("frame,requested_dx_cm,actor_before_x_cm,actor_after_x_cm,accepted_dx_cm,blocking_hit,hit_time\n"));

    // Reuse the same result so the retreat must clear the previous blocking result.
    FHitResult Hit;
    for (int32 Frame = 1; Frame <= FrameCount; ++Frame)
    {
        double RequestedDx = 4.0;
        if (Frame >= 25 && Frame <= 27)
        {
            RequestedDx = -4.0;
        }
        else if (Frame == 28)
        {
            RequestedDx = -2.0;
        }

        const FVector Before = Pawn->GetActorLocation();
        Pawn->SetActorLocation(Before + FVector(RequestedDx, 0.0, 0.0), true, &Hit);
        const FVector After = Pawn->GetActorLocation();
        const double AcceptedDx = After.X - Before.X;
        const bool ExpectBlock = (Frame >= 20 && Frame <= 24) || Frame >= 32;
        const FString Label = FString::Printf(TEXT("Frame %d"), Frame);

        TestEqual(Label + TEXT(" blocking"), bool(Hit.bBlockingHit), ExpectBlock);
        TestTrue(Label + TEXT(" stays in the lane"),
                 FMath::IsNearlyZero(After.Y, 1e-5) && FMath::IsNearlyEqual(After.Z, 50.0, 1e-5));
        if (ExpectBlock)
        {
            TestTrue(Label + TEXT(" stops at the same wall"),
                     Hit.GetComponent() == WallBox && After.X >= StopX - 1.0 && After.X <= StopX + 0.01);
            TestTrue(Label + TEXT(" displacement agrees with the blocking fraction"),
                     Hit.Time >= 0.0f && Hit.Time < 1.0f &&
                     FMath::IsNearlyEqual(AcceptedDx, RequestedDx * Hit.Time, 0.01));
        }
        else
        {
            TestEqual(Label + TEXT(" clear move resets hit time"), Hit.Time, 1.0f);
            TestTrue(Label + TEXT(" accepts the full signed step"),
                     FMath::IsNearlyEqual(AcceptedDx, RequestedDx, 1e-5));
        }

        Csv += FString::Printf(TEXT("%d,%.6f,%.6f,%.6f,%.6f,%d,%.6f\n"),
                               Frame, RequestedDx, Before.X, After.X, AcceptedDx,
                               Hit.bBlockingHit ? 1 : 0, Hit.Time);
    }

    if (HasAnyErrors())
    {
        return false;
    }
    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    return TestTrue(TEXT("Write wall release telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(Directory, TEXT("wall_release_telemetry.csv")),
                                                 FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
