#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementAngledContactNormalTest,
                                 "MovementValidation.Collision.AngledContactNormal",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementAngledContactNormalTest::RunTest(const FString& Parameters)
{
    constexpr int32 StepCount = 28;
    constexpr double StepLength = 4.0;
    constexpr double WallProjection = 100.0;
    constexpr double WallHalfThickness = 5.0;
    constexpr double SphereRadius = 18.0;
    const FVector Normal(0.6, 0.8, 0.0);
    const FVector Tangent(-0.8, 0.6, 0.0);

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
    if (!TestNotNull(TEXT("Angled wall"), Wall))
    {
        return false;
    }
    UBoxComponent* WallBox = NewObject<UBoxComponent>(Wall);
    Wall->AddInstanceComponent(WallBox);
    Wall->SetRootComponent(WallBox);
    WallBox->InitBoxExtent(FVector(WallHalfThickness, 200.0, 50.0));
    WallBox->SetWorldLocation(WallProjection * Normal + FVector(0.0, 0.0, 50.0));
    WallBox->SetWorldRotation(Normal.Rotation());
    WallBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    WallBox->SetCollisionObjectType(ECC_WorldStatic);
    WallBox->SetCollisionResponseToAllChannels(ECR_Ignore);
    WallBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    WallBox->RegisterComponent();

    struct FCase
    {
        const TCHAR* Name;
        double InitialProjection;
        double Direction;
    };
    const FCase Cases[] = {
        {TEXT("front"), 0.0, 1.0},
        {TEXT("back"), 200.0, -1.0},
    };
    FString Csv(TEXT("scenario,frame,requested_dx_cm,requested_dy_cm,requested_dz_cm,")
                TEXT("actor_before_x_cm,actor_before_y_cm,actor_before_z_cm,")
                TEXT("actor_after_x_cm,actor_after_y_cm,actor_after_z_cm,")
                TEXT("accepted_dx_cm,accepted_dy_cm,accepted_dz_cm,")
                TEXT("projection_before_cm,projection_after_cm,tangent_projection_cm,")
                TEXT("blocking_hit,hit_time,start_penetrating,normal_x,normal_y,normal_z,")
                TEXT("impact_normal_x,impact_normal_y,impact_normal_z,hit_wall\n"));

    for (const FCase& Case : Cases)
    {
        APawn* Pawn = World->SpawnActor<APawn>();
        if (!TestNotNull(FString::Printf(TEXT("%s sphere pawn"), Case.Name), Pawn))
        {
            return false;
        }
        USphereComponent* Sphere = NewObject<USphereComponent>(Pawn);
        Pawn->AddInstanceComponent(Sphere);
        Pawn->SetRootComponent(Sphere);
        Sphere->InitSphereRadius(SphereRadius);
        Sphere->SetWorldLocation(Case.InitialProjection * Normal + FVector(0.0, 0.0, 50.0));
        Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Sphere->SetCollisionObjectType(ECC_Pawn);
        Sphere->SetCollisionResponseToAllChannels(ECR_Ignore);
        Sphere->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        Sphere->RegisterComponent();

        const FVector Requested = Case.Direction * StepLength * Normal;
        const FVector ExpectedNormal = -Case.Direction * Normal;
        const double StopProjection = WallProjection - Case.Direction * (WallHalfThickness + SphereRadius);
        FHitResult Hit;
        for (int32 Frame = 1; Frame <= StepCount; ++Frame)
        {
            const FVector Before = Pawn->GetActorLocation();
            Pawn->SetActorLocation(Before + Requested, true, &Hit);
            const FVector After = Pawn->GetActorLocation();
            const FVector Accepted = After - Before;
            const double BeforeProjection = FVector::DotProduct(Before, Normal);
            const double AfterProjection = FVector::DotProduct(After, Normal);
            const double TangentProjection = FVector::DotProduct(After, Tangent);
            const bool ExpectBlock = Frame >= 20;
            const bool HitWall = Hit.GetComponent() == WallBox;
            const FString Label = FString::Printf(TEXT("%s frame %d"), Case.Name, Frame);

            TestEqual(Label + TEXT(" expected blocking"), bool(Hit.bBlockingHit), ExpectBlock);
            TestFalse(Label + TEXT(" starts outside obstacle"), bool(Hit.bStartPenetrating));
            TestTrue(Label + TEXT(" keeps tangential and vertical position"),
                     FMath::IsNearlyZero(TangentProjection, 0.001) && FMath::IsNearlyEqual(After.Z, 50.0, 0.001));
            TestTrue(Label + TEXT(" displacement follows reported fraction"),
                     Hit.Time >= 0.0f && Hit.Time <= 1.0f && Accepted.Equals(Requested * Hit.Time, 0.01));
            if (ExpectBlock)
            {
                const double RemainingGap = Case.Direction * (StopProjection - AfterProjection);
                TestTrue(Label + TEXT(" reaches expected face"),
                         HitWall && Hit.Time < 1.0f && RemainingGap >= -0.01 && RemainingGap <= 1.0);
                TestTrue(Label + TEXT(" unit sweep normal matches face"),
                         FMath::IsNearlyEqual(Hit.Normal.Size(), 1.0, 0.001) && Hit.Normal.Equals(ExpectedNormal, 0.001));
                TestTrue(Label + TEXT(" unit impact normal matches face"),
                         FMath::IsNearlyEqual(Hit.ImpactNormal.Size(), 1.0, 0.001) && Hit.ImpactNormal.Equals(ExpectedNormal, 0.001));
                TestTrue(Label + TEXT(" normals oppose motion"),
                         FVector::DotProduct(Hit.Normal, Requested) < -3.99 &&
                         FVector::DotProduct(Hit.ImpactNormal, Requested) < -3.99);
            }
            else
            {
                TestEqual(Label + TEXT(" clear hit fraction"), Hit.Time, 1.0f);
                TestTrue(Label + TEXT(" unobstructed projected position"),
                         FMath::IsNearlyEqual(AfterProjection, Case.InitialProjection + Case.Direction * Frame * StepLength, 0.001));
            }

            Csv += FString::Printf(
                TEXT("%s,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,")
                TEXT("%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%.6f,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d\n"),
                Case.Name, Frame, Requested.X, Requested.Y, Requested.Z,
                Before.X, Before.Y, Before.Z, After.X, After.Y, After.Z,
                Accepted.X, Accepted.Y, Accepted.Z, BeforeProjection, AfterProjection, TangentProjection,
                Hit.bBlockingHit ? 1 : 0, Hit.Time, Hit.bStartPenetrating ? 1 : 0,
                Hit.Normal.X, Hit.Normal.Y, Hit.Normal.Z,
                Hit.ImpactNormal.X, Hit.ImpactNormal.Y, Hit.ImpactNormal.Z, HitWall ? 1 : 0);
        }
    }

    if (HasAnyErrors())
    {
        return false;
    }
    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    return TestTrue(TEXT("Write angled contact normal telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(Directory, TEXT("angled_contact_normal_telemetry.csv")),
                                                 FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
