#include "MovementWorldTickProbe.h"

#include "Components/BoxComponent.h"
#include "Engine/World.h"

AMovementWorldTickProbe::AMovementWorldTickProbe()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;

    UBoxComponent* Body = CreateDefaultSubobject<UBoxComponent>(TEXT("Body"));
    SetRootComponent(Body);
    Body->InitBoxExtent(FVector(18.0, 18.0, 35.0));
    Body->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Body->SetCollisionObjectType(ECC_Pawn);
    Body->SetCollisionResponseToAllChannels(ECR_Ignore);
    Body->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
}

void AMovementWorldTickProbe::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);

    constexpr double Speed = 240.0;
    const FVector Before = GetActorLocation();
    Sample = {Sample.Count + 1, DeltaSeconds, GetWorld()->GetTimeSeconds(), Before.X};
    Sample.AppliedAxis = bUsesMovementInput ? ConsumeMovementInputVector().X : 1.0;
    SetActorLocation(Before + FVector(Speed * DeltaSeconds * Sample.AppliedAxis, 0.0, 0.0), true, &Sample.Hit);
    Sample.AfterX = GetActorLocation().X;
}

#if WITH_DEV_AUTOMATION_TESTS

#include "Containers/ArrayView.h"
#include "CoreGlobals.h"
#include "Engine/Engine.h"
#include "Engine/EngineBaseTypes.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
constexpr int32 StepCount = 48;
constexpr float FixedDt = 1.0f / 60.0f;
constexpr float MixedDt[] = {1.0f / 120.0f, 1.0f / 60.0f, 1.0f / 40.0f};
constexpr double Speed = 240.0;
constexpr double MaxWallX = 77.0;

float FixedStep(int32)
{
    return FixedDt;
}

float MixedStep(int32 Frame)
{
    return MixedDt[(Frame - 1) % UE_ARRAY_COUNT(MixedDt)];
}

float HitchStep(int32 Frame)
{
    if (Frame == 19)
    {
        return 1.0f / 30.0f;
    }
    if (Frame >= 20 && Frame <= 21)
    {
        return 1.0f / 120.0f;
    }
    return FixedDt;
}

struct FTickCase
{
    const TCHAR* Name;
    float (*Step)(int32 Frame);
    bool Wall;
    int32 FirstBlockingFrame;
};
constexpr FTickCase StandardCases[] = {
    {TEXT("free_fixed"), FixedStep, false, INDEX_NONE},
    {TEXT("free_mixed"), MixedStep, false, INDEX_NONE},
    {TEXT("wall_fixed"), FixedStep, true, 20},
    {TEXT("wall_mixed"), MixedStep, true, 20},
};
constexpr FTickCase HitchCases[] = {
    {TEXT("wall_hitch"), HitchStep, true, 19},
};

class FMovementTickCases : public IAutomationLatentCommand
{
public:
    FMovementTickCases(FAutomationTestBase& InTest, TConstArrayView<FTickCase> InCases, const TCHAR* InCsvName)
        : Test(InTest), Cases(InCases), CsvName(InCsvName)
    {
    }

    virtual ~FMovementTickCases() override
    {
        DestroyScratchWorld();
    }

    virtual bool Update() override
    {
        // The tick task manager queues a tick function at most once per engine frame.
        if (LastEngineFrame == GFrameCounter)
        {
            return false;
        }
        LastEngineFrame = GFrameCounter;
        const FTickCase& Case = Cases[CaseIndex];
        if (!World && !CreateScratchWorld(Case))
        {
            return true;
        }
        if (!RunStep(Case))
        {
            return true;
        }
        if (Frame < StepCount)
        {
            return false;
        }

        Test.TestEqual(FString::Printf(TEXT("%s first blocking frame"), Case.Name), FirstHit,
                       Case.FirstBlockingFrame);
        Test.TestTrue(FString::Printf(TEXT("%s elapsed world time"), Case.Name),
                      FMath::IsNearlyEqual(PreviousTime - StartTime, 0.8, 1e-6));
        Test.TestTrue(FString::Printf(TEXT("%s final displacement"), Case.Name),
                      FMath::IsNearlyEqual(PreviousX, Case.Wall ? MaxWallX : 192.0, Case.Wall ? 1.0 : 1e-4));
        DestroyScratchWorld();
        if (++CaseIndex < Cases.Num())
        {
            return false;
        }
        if (!Test.HasAnyErrors())
        {
            const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
            IFileManager::Get().MakeDirectory(*Directory, true);
            const FString Path = FPaths::Combine(Directory, CsvName);
            Test.TestTrue(TEXT("Write world tick telemetry"),
                          FFileHelper::SaveStringToFile(Csv, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
        }
        return true;
    }

private:
    bool CreateScratchWorld(const FTickCase& Case)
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
        if (Case.Wall)
        {
            AActor* Wall = World->SpawnActor<AActor>();
            if (!Test.TestNotNull(TEXT("Wall actor"), Wall))
            {
                return false;
            }
            UBoxComponent* Box = NewObject<UBoxComponent>(Wall);
            Wall->AddInstanceComponent(Box);
            Wall->SetRootComponent(Box);
            Box->InitBoxExtent(FVector(5.0, 60.0, 50.0));
            Box->SetWorldLocation(FVector(100.0, 0.0, 50.0));
            Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            Box->SetCollisionObjectType(ECC_WorldStatic);
            Box->SetCollisionResponseToAllChannels(ECR_Ignore);
            Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
            Box->RegisterComponent();
        }

        Pawn = World->SpawnActor<AMovementWorldTickProbe>(
            FVector(0.0, 0.0, 50.0), FRotator::ZeroRotator);
        if (!Test.TestNotNull(FString::Printf(TEXT("%s pawn"), Case.Name), Pawn))
        {
            return false;
        }
        World->InitializeActorsForPlay(FURL());
        World->BeginPlay();
        World->GetWorldSettings()->NotifyBeginPlay();
        Frame = 0;
        FirstHit = INDEX_NONE;
        StartTime = PreviousTime = World->GetTimeSeconds();
        PreviousX = Pawn->GetActorLocation().X;
        return Test.TestTrue(TEXT("Native tick actor began play"), Pawn->HasActorBegunPlay());
    }

    bool RunStep(const FTickCase& Case)
    {
        ++Frame;
        const float SubmittedDt = Case.Step(Frame);
        World->Tick(LEVELTICK_All, SubmittedDt);
        const FMovementWorldTickSample& Sample = Pawn->GetSample();
        if (!Test.TestTrue(FString::Printf(TEXT("%s frame %d native tick"), Case.Name, Frame),
                          Sample.Count == Frame && FMath::IsNearlyEqual(Sample.DeltaSeconds, SubmittedDt, 1e-7f) &&
                          FMath::IsNearlyEqual(Sample.WorldTime - PreviousTime, double(SubmittedDt), 1e-6) &&
                          FMath::IsNearlyEqual(Sample.BeforeX, PreviousX, 1e-6) &&
                          FMath::IsNearlyEqual(Sample.AfterX, Pawn->GetActorLocation().X, 1e-6)))
        {
            return false;
        }
        if (Sample.Hit.bBlockingHit)
        {
            if (FirstHit == INDEX_NONE)
            {
                FirstHit = Frame;
            }
            Test.TestTrue(TEXT("Blocked sweep stops at the wall"), Case.Wall && Sample.AfterX <= MaxWallX + 1e-4);
        }
        else
        {
            Test.TestTrue(TEXT("Clear sweep moves using received delta"),
                          FMath::IsNearlyEqual(Sample.AfterX - Sample.BeforeX, Speed * Sample.DeltaSeconds, 1e-5));
        }
        Csv += FString::Printf(TEXT("%s,%d,%.9f,%.9f,%.9f,%.6f,%.6f,%d,%.6f\n"),
                               Case.Name, Frame, SubmittedDt, Sample.DeltaSeconds, Sample.WorldTime - StartTime,
                               Sample.BeforeX, Sample.AfterX, Sample.Hit.bBlockingHit ? 1 : 0,
                               Sample.Hit.bBlockingHit ? Sample.Hit.Time : 1.0f);
        PreviousTime = Sample.WorldTime;
        PreviousX = Sample.AfterX;
        return true;
    }

    void DestroyScratchWorld()
    {
        if (World)
        {
            World->EndPlay(EEndPlayReason::LevelTransition);
            World->DestroyWorld(false);
            GEngine->DestroyWorldContext(World);
            World = nullptr;
            Pawn = nullptr;
        }
    }

    FAutomationTestBase& Test;
    TConstArrayView<FTickCase> Cases;
    const TCHAR* CsvName;
    UWorld* World = nullptr;
    AMovementWorldTickProbe* Pawn = nullptr;
    uint64 LastEngineFrame = TNumericLimits<uint64>::Max();
    int32 CaseIndex = 0;
    int32 Frame = 0;
    int32 FirstHit = INDEX_NONE;
    double StartTime = 0.0;
    double PreviousTime = 0.0;
    double PreviousX = 0.0;
    FString Csv{TEXT("scenario,frame,submitted_dt,tick_dt,world_time,actor_before_x,actor_after_x,blocking_hit,hit_time\n")};
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementWorldTickTest, "MovementValidation.Collision.WorldTick",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementWorldTickTest::RunTest(const FString& Parameters)
{
    FAutomationTestFramework::Get().EnqueueLatentCommand(
        MakeShared<FMovementTickCases>(*this, MakeArrayView(StandardCases), TEXT("world_tick_telemetry.csv")));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMovementWorldTickHitchTest, "MovementValidation.Collision.WorldTickHitch",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FMovementWorldTickHitchTest::RunTest(const FString& Parameters)
{
    FAutomationTestFramework::Get().EnqueueLatentCommand(
        MakeShared<FMovementTickCases>(*this, MakeArrayView(HitchCases), TEXT("world_tick_hitch_telemetry.csv")));
    return true;
}

#endif
