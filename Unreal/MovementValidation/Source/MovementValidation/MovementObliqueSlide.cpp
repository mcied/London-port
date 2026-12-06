#if WITH_DEV_AUTOMATION_TESTS

#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/FloatingPawnMovement.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementObliqueSlideTest, "MovementValidation.Collision.ObliqueSlide",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementObliqueSlideTest::RunTest(const FString& Parameters)
{
    constexpr double WallFaceX = 95.0;
    constexpr float SphereRadius = 12.0f;
    constexpr double ContactX = WallFaceX - SphereRadius;
    constexpr double PositionTolerance = 1e-4;
    const FVector Start(0.0, 0.0, 50.0);
    const FVector Delta(120.0, 40.0, 0.0);
    const FVector FaceNormal(-1.0, 0.0, 0.0);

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

    UBoxComponent* WallBox = NewObject<UBoxComponent>(Wall);
    Wall->AddInstanceComponent(WallBox);
    Wall->SetRootComponent(WallBox);
    WallBox->InitBoxExtent(FVector(5.0, 150.0, 50.0));
    WallBox->SetWorldLocation(FVector(WallFaceX + 5.0, 0.0, 50.0));
    WallBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    WallBox->SetCollisionObjectType(ECC_WorldStatic);
    WallBox->SetCollisionResponseToAllChannels(ECR_Ignore);
    WallBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    WallBox->RegisterComponent();

    USphereComponent* Sphere = NewObject<USphereComponent>(Pawn);
    Pawn->AddInstanceComponent(Sphere);
    Pawn->SetRootComponent(Sphere);
    Sphere->InitSphereRadius(SphereRadius);
    Sphere->SetWorldLocation(Start);
    Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Sphere->SetCollisionObjectType(ECC_Pawn);
    Sphere->SetCollisionResponseToAllChannels(ECR_Ignore);
    Sphere->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
    Sphere->RegisterComponent();

    // Use the base movement helpers through a concrete pawn movement component.
    // The test drives the sweeps directly, without movement input or component ticks.
    UFloatingPawnMovement* Movement = NewObject<UFloatingPawnMovement>(Pawn);
    Pawn->AddInstanceComponent(Movement);
    Movement->RegisterComponent();
    Movement->SetUpdatedComponent(Sphere);

    FHitResult ApproachHit;
    Movement->SafeMoveUpdatedComponent(Delta, Sphere->GetComponentQuat(), true, ApproachHit);
    const FVector Approach = Sphere->GetComponentLocation();
    if (!TestTrue(TEXT("Approach hits the broad wall face without starting in penetration"),
                  ApproachHit.IsValidBlockingHit() && ApproachHit.GetComponent() == WallBox &&
                  ApproachHit.Normal.Equals(FaceNormal, PositionTolerance) &&
                  ApproachHit.Time > 0.0f && ApproachHit.Time < 1.0f))
    {
        return false;
    }

    TestTrue(TEXT("Approach stops near the face at the accepted sweep fraction"),
             Approach.X >= ContactX - 2.0 && Approach.X <= ContactX + PositionTolerance &&
             Approach.Equals(Start + Delta * ApproachHit.Time, PositionTolerance));
    TestFalse(TEXT("Approach center has no wall overlap"),
              WallBox->ComponentOverlapComponent(Sphere, Approach, Sphere->GetComponentQuat(),
                                                 FCollisionQueryParams::DefaultQueryParam));

    const float RemainingFraction = 1.0f - ApproachHit.Time;
    const FVector RequestedSlide = Movement->ComputeSlideVector(Delta, RemainingFraction, ApproachHit.Normal, ApproachHit);
    const FVector ExpectedSlide(0.0, Delta.Y * RemainingFraction, 0.0);
    TestTrue(TEXT("The requested residual discards the face-normal motion"),
             RequestedSlide.Equals(ExpectedSlide, PositionTolerance) && RequestedSlide.Y > 0.0);

    // SlideAlongSurface takes the initial blocking hit and replaces it with the slide result.
    FHitResult SlideHit = ApproachHit;
    const float SlideFraction = Movement->SlideAlongSurface(Delta, RemainingFraction, ApproachHit.Normal, SlideHit);
    const FVector Final = Sphere->GetComponentLocation();
    TestTrue(TEXT("Slide accepts the complete tangent motion without a second hit"),
             !SlideHit.bBlockingHit && !SlideHit.bStartPenetrating && SlideHit.Time == 1.0f &&
             FMath::IsNearlyEqual(SlideFraction, 1.0f, 1e-6f) &&
             (Final - Approach).Equals(ExpectedSlide, PositionTolerance) &&
             FMath::IsNearlyEqual(Final.Y, Start.Y + Delta.Y, PositionTolerance));
    TestFalse(TEXT("The final sphere has no wall overlap"),
              WallBox->ComponentOverlapComponent(Sphere, Final, Sphere->GetComponentQuat(),
                                                 FCollisionQueryParams::DefaultQueryParam));

    if (HasAnyErrors())
    {
        return false;
    }
    FString Csv(TEXT("wall_face_x,sphere_radius,start_x,start_y,requested_dx,requested_dy,approach_x,approach_y,")
                TEXT("approach_hit_fraction,approach_normal_x,approach_normal_y,approach_blocking_hit,")
                TEXT("approach_start_penetrating,remaining_fraction,requested_slide_dx,requested_slide_dy,")
                TEXT("final_x,final_y,slide_applied_fraction,slide_blocking_hit,slide_start_penetrating\n"));
    Csv += FString::Printf(TEXT("%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d,")
                           TEXT("%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d\n"),
                           WallFaceX, SphereRadius, Start.X, Start.Y, Delta.X, Delta.Y, Approach.X, Approach.Y,
                           ApproachHit.Time, ApproachHit.Normal.X, ApproachHit.Normal.Y, ApproachHit.bBlockingHit ? 1 : 0,
                           ApproachHit.bStartPenetrating ? 1 : 0, RemainingFraction, RequestedSlide.X, RequestedSlide.Y,
                           Final.X, Final.Y, SlideFraction, SlideHit.bBlockingHit ? 1 : 0,
                           SlideHit.bStartPenetrating ? 1 : 0);
    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    const FString Path = FPaths::Combine(Directory, TEXT("oblique_slide_telemetry.csv"));
    return TestTrue(TEXT("Write oblique slide telemetry"),
                    FFileHelper::SaveStringToFile(Csv, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
}

#endif
