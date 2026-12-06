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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementDirectionalPlaneTest, "MovementValidation.Collision.DirectionalPlane",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementDirectionalPlaneTest::RunTest(const FString& Parameters)
{
    constexpr double Dt = 1.0 / 60.0;
    constexpr double PlaneDistance = 70.0;
    constexpr int32 StepCount = 28;
    const FVector Normal(0.6, 0.8, 0.0);
    const FVector Tangent(-0.8, 0.6, 0.0);
    const FVector ChildOffset = -12.0 * Normal;
    struct FCase
    {
        const TCHAR* Name;
        double InitialProjection;
        FVector Step;
        int32 ActorCrossing;
        int32 ChildCrossing;
    };
    const FCase Cases[] = {
        {TEXT("forward"), 0.0, 4.0 * Normal, 18, 21},
        {TEXT("reverse"), 112.0, -4.0 * Normal, 11, 8},
        {TEXT("tangent"), 68.0, 4.0 * Tangent, INDEX_NONE, INDEX_NONE},
    };

    const auto Project = [&Normal](const FVector& Position)
    {
        return FVector::DotProduct(Normal, Position);
    };
    const auto Crosses = [&Project](const FVector& Before, const FVector& After)
    {
        return (Project(Before) >= PlaneDistance) != (Project(After) >= PlaneDistance);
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

    FString Csv(TEXT("scenario,frame,dt_seconds,requested_dx,requested_dy,actor_before_x,actor_before_y,")
                TEXT("actor_after_x,actor_after_y,component_before_x,component_before_y,")
                TEXT("component_after_x,component_after_y,blocking_hit\n"));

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
        Origin->SetWorldLocation(Case.InitialProjection * Normal + FVector(0.0, 0.0, 50.0));
        Origin->RegisterComponent();

        UBoxComponent* Child = NewObject<UBoxComponent>(Pawn);
        Pawn->AddInstanceComponent(Child);
        Child->SetupAttachment(Origin);
        Child->SetRelativeLocation(ChildOffset);
        Child->InitBoxExtent(FVector(18.0, 18.0, 35.0));
        Child->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Child->SetCollisionObjectType(ECC_Pawn);
        Child->SetCollisionResponseToAllChannels(ECR_Ignore);
        Child->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        Child->RegisterComponent();

        TArray<int32> ActorCrossings;
        TArray<int32> ChildCrossings;
        for (int32 Frame = 1; Frame <= StepCount; ++Frame)
        {
            const FVector ActorBefore = Pawn->GetActorLocation();
            const FVector ChildBefore = Child->GetComponentLocation();
            FHitResult Hit;
            Child->MoveComponent(Case.Step, Child->GetComponentQuat(), true, &Hit);
            const FVector ChildSwept = Child->GetComponentLocation();
            {
                FScopedPreventAttachedComponentMove PreserveChildWorldTransform(Child);
                Pawn->SetActorLocation(ActorBefore + (ChildSwept - ChildBefore));
            }
            const FVector ActorAfter = Pawn->GetActorLocation();
            const FVector ChildAfter = Child->GetComponentLocation();
            const double ExpectedProjection = Case.InitialProjection + Frame * Project(Case.Step);
            if (!TestTrue(FString::Printf(TEXT("%s frame %d movement and offset"), Case.Name, Frame),
                          !Hit.bBlockingHit &&
                          (ActorAfter - ActorBefore).Equals(Case.Step, 1e-5) &&
                          ChildAfter.Equals(ChildSwept, 1e-5) &&
                          (ChildAfter - ChildBefore).Equals(Case.Step, 1e-5) &&
                          (ChildAfter - ActorAfter).Equals(ChildOffset, 1e-5) &&
                          FMath::IsNearlyEqual(Project(ActorAfter), ExpectedProjection, 1e-5) &&
                          FMath::IsNearlyEqual(Project(ChildAfter), ExpectedProjection - 12.0, 1e-5)))
            {
                return false;
            }
            if (Crosses(ActorBefore, ActorAfter))
            {
                ActorCrossings.Add(Frame);
            }
            if (Crosses(ChildBefore, ChildAfter))
            {
                ChildCrossings.Add(Frame);
            }
            Csv += FString::Printf(TEXT("%s,%d,%.9f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d\n"),
                                   Case.Name, Frame, Dt, Case.Step.X, Case.Step.Y, ActorBefore.X, ActorBefore.Y,
                                   ActorAfter.X, ActorAfter.Y, ChildBefore.X, ChildBefore.Y, ChildAfter.X, ChildAfter.Y,
                                   Hit.bBlockingHit ? 1 : 0);
        }

        TestTrue(FString::Printf(TEXT("%s actor crossing frames"), Case.Name),
                 Case.ActorCrossing == INDEX_NONE ? ActorCrossings.IsEmpty() :
                 ActorCrossings.Num() == 1 && ActorCrossings[0] == Case.ActorCrossing);
        TestTrue(FString::Printf(TEXT("%s component crossing frames"), Case.Name),
                 Case.ChildCrossing == INDEX_NONE ? ChildCrossings.IsEmpty() :
                 ChildCrossings.Num() == 1 && ChildCrossings[0] == Case.ChildCrossing);
    }

    if (HasAnyErrors())
    {
        return false;
    }
    const FString OutputDirectory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*OutputDirectory, true);
    return TestTrue(TEXT("Write directional plane telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(OutputDirectory, TEXT("directional_plane_telemetry.csv")),
                                                  FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
