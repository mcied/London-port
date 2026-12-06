#if WITH_DEV_AUTOMATION_TESTS

#include "CollisionShape.h"
#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementInitialOverlapTest, "MovementValidation.Collision.InitialOverlap",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementInitialOverlapTest::RunTest(const FString& Parameters)
{
    constexpr double WallNearFace = 95.0;
    constexpr float Radius = 18.0f;
    constexpr double InitialDepth = 2.0;
    const FVector Start(WallNearFace - Radius + InitialDepth, 0.0, 50.0);
    const FVector ExitDirection(-1.0, 0.0, 0.0);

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
    WallBox->SetWorldLocation(FVector(100.0, 0.0, 50.0));
    WallBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    WallBox->SetCollisionObjectType(ECC_WorldStatic);
    WallBox->SetCollisionResponseToAllChannels(ECR_Ignore);
    WallBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    WallBox->RegisterComponent();

    struct FCase
    {
        const TCHAR* Name;
        double RequestedX;
        bool Inward;
    };
    const FCase Cases[] = {
        {TEXT("inward"), 4.0, true},
        {TEXT("outward"), -4.0, false},
    };
    FString Csv(TEXT("scenario,requested_dx_cm,actor_before_x_cm,actor_before_y_cm,actor_before_z_cm,")
                TEXT("actor_after_x_cm,actor_after_y_cm,actor_after_z_cm,accepted_dx_cm,")
                TEXT("initial_overlap,mtd_x,mtd_y,mtd_z,mtd_depth_cm,movement_dot_mtd,")
                TEXT("blocking_hit,start_penetrating,hit_time,penetration_depth_cm,")
                TEXT("normal_x,normal_y,normal_z,impact_normal_x,impact_normal_y,impact_normal_z,")
                TEXT("hit_wall,final_overlap,final_mtd_depth_cm\n"));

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
        Sphere->InitSphereRadius(Radius);
        Sphere->SetWorldLocation(Start);
        Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Sphere->SetCollisionObjectType(ECC_Pawn);
        Sphere->SetCollisionResponseToAllChannels(ECR_Ignore);
        Sphere->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        Sphere->RegisterComponent();

        FMTDResult InitialMTD;
        const bool InitiallyOverlapping = WallBox->ComputePenetration(
            InitialMTD, FCollisionShape::MakeSphere(Radius), Start, FQuat::Identity);
        const FString Label(Case.Name);
        TestTrue(Label + TEXT(" starts with measured shallow overlap"), InitiallyOverlapping);
        TestTrue(Label + TEXT(" MTD points out of the near face"), InitialMTD.Direction.Equals(ExitDirection, 0.001));
        TestTrue(Label + TEXT(" MTD depth matches geometry"), FMath::IsNearlyEqual(double(InitialMTD.Distance), InitialDepth, 0.25));

        const FVector Requested(Case.RequestedX, 0.0, 0.0);
        const double MovementDotMTD = FVector::DotProduct(Requested.GetSafeNormal(), InitialMTD.Direction);
        FHitResult Hit;
        // PrimitiveComponent.cpp ShouldIgnoreHitResult permits movement along the MTD exit direction.
        // Direct component movement does not call MovementComponent::ResolvePenetration.
        Sphere->MoveComponent(Requested, Sphere->GetComponentQuat(), true, &Hit);
        const FVector After = Pawn->GetActorLocation();
        const double AcceptedX = After.X - Start.X;
        FMTDResult FinalMTD;
        const bool FinallyOverlapping = WallBox->ComputePenetration(
            FinalMTD, FCollisionShape::MakeSphere(Radius), After, FQuat::Identity);

        TestEqual(Label + TEXT(" blocking result"), bool(Hit.bBlockingHit), Case.Inward);
        TestEqual(Label + TEXT(" initial penetration reported by movement"), bool(Hit.bStartPenetrating), Case.Inward);
        TestTrue(Label + TEXT(" preserves lane"),
                 FMath::IsNearlyZero(After.Y, 0.001) && FMath::IsNearlyEqual(After.Z, 50.0, 0.001));
        if (Case.Inward)
        {
            TestTrue(Label + TEXT(" opposes MTD"), MovementDotMTD < -0.999);
            TestTrue(Label + TEXT(" zero-time block preserves start"), Hit.Time == 0.0f && After.Equals(Start, 0.001));
            TestTrue(Label + TEXT(" identifies wall and exit normals"),
                     Hit.GetComponent() == WallBox && Hit.Normal.Equals(ExitDirection, 0.001) &&
                     Hit.ImpactNormal.Equals(ExitDirection, 0.001));
            TestTrue(Label + TEXT(" hit depth matches measured MTD"),
                     Hit.PenetrationDepth > 0.0f && FMath::IsNearlyEqual(Hit.PenetrationDepth, InitialMTD.Distance, 0.25f));
            TestTrue(Label + TEXT(" direct blocked move retains overlap"),
                     FinallyOverlapping && FMath::IsNearlyEqual(FinalMTD.Distance, InitialMTD.Distance, 0.25f));
        }
        else
        {
            TestTrue(Label + TEXT(" follows MTD"), MovementDotMTD > 0.999);
            TestTrue(Label + TEXT(" accepts complete exit step"),
                     Hit.Time == 1.0f && After.Equals(Start + Requested, 0.001));
            TestFalse(Label + TEXT(" clears geometric overlap"), FinallyOverlapping);
        }

        Csv += FString::Printf(
            TEXT("%s,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%.6f,%.6f,%.6f,%.6f,%.6f,")
            TEXT("%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d,%.6f\n"),
            Case.Name, Case.RequestedX, Start.X, Start.Y, Start.Z, After.X, After.Y, After.Z, AcceptedX,
            InitiallyOverlapping ? 1 : 0, InitialMTD.Direction.X, InitialMTD.Direction.Y, InitialMTD.Direction.Z,
            InitialMTD.Distance, MovementDotMTD, Hit.bBlockingHit ? 1 : 0, Hit.bStartPenetrating ? 1 : 0,
            Hit.Time, Hit.PenetrationDepth, Hit.Normal.X, Hit.Normal.Y, Hit.Normal.Z,
            Hit.ImpactNormal.X, Hit.ImpactNormal.Y, Hit.ImpactNormal.Z, Hit.GetComponent() == WallBox ? 1 : 0,
            FinallyOverlapping ? 1 : 0, FinalMTD.Distance);
    }

    if (HasAnyErrors())
    {
        return false;
    }
    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    return TestTrue(TEXT("Write initial overlap telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *FPaths::Combine(Directory, TEXT("initial_overlap_telemetry.csv")),
                                                 FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
