#include "VerificationDirector.h"

#include "DayCycle.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMisc.h"
#include "HalqavarCharacter.h"
#include "HalqavarHUD.h"
#include "Kismet/GameplayStatics.h"
#include "LandmarkMarker.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RouteMarker.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogHalqavarCheck, Log, All);

namespace
{
	constexpr float WarmupSeconds = 6.f;
	constexpr float SettleSeconds = 2.5f;   // Lumen, streaming and temporal AA converge before measuring
	constexpr float MeasureSeconds = 1.f;
	constexpr float StandSeconds = 1.5f;
	constexpr float ArriveDistance = 60.f;   // tight enough that every stair flight has to be climbed properly
	constexpr float StuckSeconds = 4.f;
	constexpr float WalkTimeout = 180.f;
	constexpr float LongLeg = 2000.f;
	constexpr float CapsuleLift = 100.f;     // route points lie on the ground, the pawn's origin is mid-capsule
}

AVerificationDirector::AVerificationDirector()
{
	PrimaryActorTick.bCanEverTick = true;
}

bool AVerificationDirector::IsRequested()
{
	FString Unused;
	return FParse::Value(FCommandLine::Get(), TEXT("HalqavarShots="), Unused) || FParse::Param(FCommandLine::Get(), TEXT("HalqavarWalk"));
}

AHalqavarCharacter* AVerificationDirector::GetExplorer() const
{
	return Cast<AHalqavarCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
}

void AVerificationDirector::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("HalqavarShots="), ShotDir);
	bWalk = FParse::Param(FCommandLine::Get(), TEXT("HalqavarWalk"));
	for (ALandmarkMarker* Landmark : ALandmarkMarker::GetSorted(GetWorld()))
	{
		Landmarks.Add(Landmark);
	}
	Report(TEXT("landmarks_present"), Landmarks.Num() > 0, FString::Printf(TEXT("%d landmarks"), Landmarks.Num()));

	float Hour = 0.f;
	if (FParse::Value(FCommandLine::Get(), TEXT("HalqavarHour="), Hour))
	{
		ADayCycle* Cycle = ADayCycle::Find(GetWorld());
		Report(TEXT("day_cycle_present"), Cycle != nullptr, FString::Printf(TEXT("hour %.2f"), Hour));
		if (Cycle)
		{
			Cycle->SetHour(Hour);
		}
	}
}

void AVerificationDirector::Report(const FString& Name, bool bPass, const FString& Detail)
{
	Failures += bPass ? 0 : 1;
	UE_LOG(LogHalqavarCheck, Display, TEXT("HALQAVAR_CHECK %s %s | %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Name, *Detail);
}

void AVerificationDirector::EnterPhase(EPhase Next)
{
	Phase = Next;
	Index = 0;
	PhaseTime = 0.f;
	bStepStarted = false;
	if (Phase == EPhase::Walking)
	{
		TActorIterator<ARouteMarker> Marker(GetWorld());
		if (Marker)
		{
			for (const FVector& Point : Marker->Points)
			{
				Route.Add(Point + FVector(0.f, 0.f, CapsuleLift));
			}
		}
		AHalqavarCharacter* Explorer = GetExplorer();
		if (!Explorer || Route.Num() < 2)
		{
			Report(TEXT("walk_route"), false, TEXT("needs a pawn and at least two route points"));
			Finish();
			return;
		}
		Explorer->SetFlying(false);
		Explorer->SetActorLocation(Route[0], false, nullptr, ETeleportType::TeleportPhysics);
		Index = 1;
		StuckTime = 0.f;
		BestDistance = TNumericLimits<float>::Max();
	}
}

void AVerificationDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	PhaseTime += DeltaSeconds;
	switch (Phase)
	{
	case EPhase::Warmup:
		if (!bShotTaken && !ShotDir.IsEmpty() && PhaseTime > WarmupSeconds - 1.f)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::Combine(ShotDir, TEXT("hud.png")), false, false);
			bShotTaken = true;
		}
		if (PhaseTime > WarmupSeconds)
		{
			if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
			{
				// A nudged mouse would turn the camera away from what is being checked. The character takes input separately.
				PC->DisableInput(PC);
				if (APawn* Pawn = PC->GetPawn())
				{
					Pawn->DisableInput(PC);
				}
				if (AHalqavarHUD* HUD = PC->GetHUD<AHalqavarHUD>())
				{
					HUD->bHidden = true;
				}
			}
			EnterPhase(!ShotDir.IsEmpty() ? EPhase::Shots : EPhase::Standing);
		}
		break;
	case EPhase::Shots:
		TickShots(DeltaSeconds);
		break;
	case EPhase::Standing:
		TickStanding();
		break;
	case EPhase::Walking:
		TickWalking(DeltaSeconds);
		break;
	default:
		break;
	}
}

void AVerificationDirector::TickShots(float DeltaSeconds)
{
	if (!Landmarks.IsValidIndex(Index))
	{
		if (bWalk)
		{
			EnterPhase(EPhase::Standing);
		}
		else
		{
			Finish();
		}
		return;
	}
	const ALandmarkMarker& Landmark = *Landmarks[Index];
	if (!bStepStarted)
	{
		GetExplorer()->TravelTo(Landmark);
		bStepStarted = true;
		bShotTaken = false;
		PhaseTime = 0.f;
		StepTime = 0.f;
		StepFrames = 0;
		return;
	}
	if (PhaseTime < SettleSeconds)
	{
		return;
	}
	if (StepTime < MeasureSeconds)
	{
		StepTime += DeltaSeconds;
		++StepFrames;
		return;
	}
	if (!bShotTaken)
	{
		const float FrameMs = 1000.f * StepTime / FMath::Max(1, StepFrames);
		Report(FString::Printf(TEXT("frame_time_%02d"), Index), FrameMs < 33.3f, FString::Printf(TEXT("%s: %.2f ms (%.0f fps)"), *Landmark.Title, FrameMs, 1000.f / FrameMs));
		const FString Name = FString::Printf(TEXT("%02d_%s.png"), Index, *Landmark.Title.Replace(TEXT(" "), TEXT("_")).Replace(TEXT("'"), TEXT("")));
		FScreenshotRequest::RequestScreenshot(FPaths::Combine(ShotDir, Name), false, false);
		bShotTaken = true;
		PhaseTime = SettleSeconds;
		return;
	}
	if (PhaseTime > SettleSeconds + 0.4f)
	{
		++Index;
		bStepStarted = false;
	}
}

void AVerificationDirector::TickStanding()
{
	while (Landmarks.IsValidIndex(Index) && Landmarks[Index]->bAerial)
	{
		++Index;
	}
	if (!Landmarks.IsValidIndex(Index))
	{
		if (bWalk)
		{
			EnterPhase(EPhase::Walking);
		}
		else
		{
			Finish();
		}
		return;
	}
	AHalqavarCharacter* Explorer = GetExplorer();
	if (!bStepStarted)
	{
		Explorer->TravelTo(*Landmarks[Index]);
		bStepStarted = true;
		PhaseTime = 0.f;
		return;
	}
	if (PhaseTime > StandSeconds)
	{
		const float Drop = Landmarks[Index]->GetActorLocation().Z - Explorer->GetActorLocation().Z;
		const bool bGrounded = Explorer->GetCharacterMovement()->IsMovingOnGround();
		Report(FString::Printf(TEXT("stands_%02d"), Index), bGrounded && FMath::Abs(Drop) < 400.f,
			FString::Printf(TEXT("%s: grounded=%d, settled %.0f cm below marker"), *Landmarks[Index]->Title, bGrounded, Drop));
		++Index;
		bStepStarted = false;
	}
}

void AVerificationDirector::TickWalking(float DeltaSeconds)
{
	AHalqavarCharacter* Explorer = GetExplorer();
	const FVector Here = Explorer->GetActorLocation();
	const FVector Target = Route[Index];
	const float Distance = FVector::Dist2D(Here, Target);

	if (Distance < ArriveDistance)
	{
		Report(FString::Printf(TEXT("walk_leg_%02d"), Index), FMath::Abs(Here.Z - Target.Z) < 80.f,
			FString::Printf(TEXT("reached route point %d after %.1f s, height error %.0f cm"), Index, PhaseTime, Here.Z - Target.Z));
		BestDistance = TNumericLimits<float>::Max();
		StuckTime = 0.f;
		if (++Index >= Route.Num())
		{
			Finish();
		}
		return;
	}

	// Progress is counted in steps, because one frame at high frame rates covers less than a step.
	StuckTime += DeltaSeconds;
	if (Distance < BestDistance - 20.f)
	{
		BestDistance = Distance;
		StuckTime = 0.f;
	}
	if (StuckTime > StuckSeconds || PhaseTime > WalkTimeout)
	{
		Report(FString::Printf(TEXT("walk_leg_%02d"), Index), false,
			FString::Printf(TEXT("stuck at (%.0f, %.0f, %.0f), %.0f cm short of route point %d"), Here.X, Here.Y, Here.Z, Distance, Index));
		Finish();
		return;
	}
	// Run the long straight streets, walk the stairs.
	Explorer->GetCharacterMovement()->MaxWalkSpeed = FVector::Dist2D(Route[Index - 1], Target) > LongLeg && Distance > 500.f ? 1500.f : 400.f;
	Explorer->AddMovementInput((Target - Here).GetSafeNormal2D());
}

void AVerificationDirector::Finish()
{
	Phase = EPhase::Done;
	UE_LOG(LogHalqavarCheck, Display, TEXT("HALQAVAR_CHECK DONE | %d failure(s)"), Failures);
	FPlatformMisc::RequestExit(false);
}
