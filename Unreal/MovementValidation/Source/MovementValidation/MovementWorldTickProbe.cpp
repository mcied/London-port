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
    SetActorLocation(Before + FVector(Speed * DeltaSeconds, 0.0, 0.0), true, &Sample.Hit);
    Sample.AfterX = GetActorLocation().X;
}

#if WITH_DEV_AUTOMATION_TESTS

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
struct FTickCase
{
    const TCHAR* Name;
    bool Mixed;
    bool Wall;
};
constexpr FTickCase Cases[] = {
    {TEXT("free_fixed"), false, false},
    {TEXT("free_mixed"), true, false},
    {TEXT("wall_fixed"), false, true},
    {TEXT("wall_mixed"), true, true},
};

class FMovementTickCases : public IAutomationLatentCommand
{
public:
    explicit FMovementTickCases(FAutomationTestBase& InTest) : Test(InTest) {}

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
                       Case.Wall ? 20 : INDEX_NONE);
        Test.TestTrue(FString::Printf(TEXT("%s elapsed world time"), Case.Name),
                      FMath::IsNearlyEqual(PreviousTime - StartTime, 0.8, 1e-6));
        Test.TestTrue(FString::Printf(TEXT("%s final displacement"), Case.Name),
                      FMath::IsNearlyEqual(PreviousX, Case.Wall ? MaxWallX : 192.0, Case.Wall ? 1.0 : 1e-4));
        DestroyScratchWorld();
        if (++CaseIndex < UE_ARRAY_COUNT(Cases))
        {
            return false;
        }
        if (!Test.HasAnyErrors())
        {
            const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("MovementValidation"));
            IFileManager::Get().MakeDirectory(*Directory, true);
            const FString Path = FPaths::Combine(Directory, TEXT("world_tick_telemetry.csv"));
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
        const float SubmittedDt = Case.Mixed ? MixedDt[Frame % UE_ARRAY_COUNT(MixedDt)] : FixedDt;
        ++Frame;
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
    FAutomationTestFramework::Get().EnqueueLatentCommand(MakeShared<FMovementTickCases>(*this));
    return true;
}

#endif
