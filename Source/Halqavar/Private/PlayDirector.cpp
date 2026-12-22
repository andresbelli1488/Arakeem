#include "PlayDirector.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DayCycle.h"
#include "EngineUtils.h"
#include "Flapwing.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMisc.h"
#include "HalqavarCharacter.h"
#include "HingedDoor.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "ScorePlayer.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogHalqavarPlay, Log, All);

APlayDirector::APlayDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
}

bool APlayDirector::IsRequested()
{
	FString Unused;
	return FParse::Value(FCommandLine::Get(), TEXT("HalqavarPlayTest="), Unused);
}

void APlayDirector::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("HalqavarPlayTest="), ShotDir);
}

void APlayDirector::Report(const TCHAR* Name, bool bPass, const FString& Detail)
{
	Failures += bPass ? 0 : 1;
	UE_LOG(LogHalqavarPlay, Display, TEXT("HALQAVAR_PLAY %s %s | %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), Name, *Detail);
}

void APlayDirector::Shoot(const TCHAR* Name)
{
	if (!bShot)
	{
		bShot = true;
		FScreenshotRequest::RequestScreenshot(FPaths::Combine(ShotDir, FString(Name) + TEXT(".png")), true, false);
	}
}

void APlayDirector::Next()
{
	++Step;
	StepTime = 0.f;
	bShot = false;
}

void APlayDirector::PlaceAtDoor(float Outside)
{
	const FTransform Frame = Door->GetActorTransform();
	Player->GetCharacterMovement()->StopMovementImmediately();
	Player->SetActorLocation(Frame.TransformPosition(FVector(Outside, 0.f, 110.f)), false, nullptr, ETeleportType::TeleportPhysics);
	Player->GetController()->SetControlRotation(FRotator(-6.f, Frame.Rotator().Yaw + 180.f, 0.f));
}

void APlayDirector::WalkTowards(const FVector& Target)
{
	Player->AddMovementInput((Target - Player->GetActorLocation()).GetSafeNormal2D());
}

void APlayDirector::LookFrom(float YawOffset, float Pitch)
{
	Player->GetController()->SetControlRotation(FRotator(Pitch, Wing->GetActorRotation().Yaw + YawOffset, 0.f));
}

void APlayDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	StepTime += DeltaSeconds;
	const float LocalX = Door && Player ? Door->GetActorTransform().InverseTransformPosition(Player->GetActorLocation()).X : 0.f;
	switch (Step)
	{
	case 0:
	{   // let shaders and streaming settle, then find what the session needs
		if (StepTime < 8.f)
		{
			return;
		}
		Player = Cast<AHalqavarCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
		if (TActorIterator<AHingedDoor> It(GetWorld()); It) { Door = *It; }
		if (TActorIterator<AFlapwing> It(GetWorld()); It) { Wing = *It; }
		Report(TEXT("actors_present"), Player && Door && Wing, FString::Printf(TEXT("player=%d door=%d saltwing=%d"), Player != nullptr, Door != nullptr, Wing != nullptr));
		if (!Player || !Door || !Wing)
		{
			Finish();
			return;
		}
		TArray<UStaticMeshComponent*> Garments;
		Player->GetComponents(Garments);
		const int32 Dressed = Garments.FilterByPredicate([](const UStaticMeshComponent* Piece) { return Piece->GetStaticMesh() != nullptr; }).Num();
		Report(TEXT("body_animated"), Player->GetMesh()->GetAnimInstance() && Dressed >= 6, FString::Printf(TEXT("%d garments"), Dressed));
		PlaceAtDoor(520.f);
		Next();
		break;
	}
	case 1:   // a closed door must stop the player
		WalkTowards(Door->GetActorLocation() - Door->GetActorForwardVector() * 400.f);
		if (StepTime > 0.6f) { Shoot(TEXT("play_01_walking")); }
		if (StepTime > 3.f)
		{
			Report(TEXT("closed_door_blocks"), LocalX > 20.f, FString::Printf(TEXT("stopped %.0f cm outside"), LocalX));
			Report(TEXT("door_prompt"), Player->GetUsePrompt().Contains(TEXT("Open")), Player->GetUsePrompt());
			Player->UseNearest();
			Next();
		}
		break;
	case 2:
		if (StepTime > 0.6f) { Shoot(TEXT("play_02_door_opening")); }
		if (StepTime > 1.4f)
		{
			Report(TEXT("door_opens"), Door->IsFullyOpen(), TEXT("fully open"));
			Next();
		}
		break;
	case 3:
		if (LocalX > -350.f) { WalkTowards(Door->GetActorLocation() - Door->GetActorForwardVector() * 500.f); }
		if (StepTime > 3.f) { Shoot(TEXT("play_03_inside")); }
		if (StepTime > 3.6f)
		{
			Report(TEXT("walks_inside"), LocalX < -300.f, FString::Printf(TEXT("%.0f cm inside"), -LocalX));
			Next();
		}
		break;
	case 4:
		WalkTowards(Door->GetActorLocation() + Door->GetActorForwardVector() * 900.f);
		if (StepTime > 3.5f)
		{
			Report(TEXT("walks_out"), LocalX > 200.f, FString::Printf(TEXT("%.0f cm outside"), LocalX));
			const AScorePlayer* Score = AScorePlayer::Find(GetWorld());
			Report(TEXT("ground_music"), Score && Score->IsAudible(), Score ? Score->GetPieceName() : TEXT("no score player"));
			FVector Beside;
			const bool bRoom = Wing->FindExit(36.f, 90.f, Player, Beside);
			Report(TEXT("saltwing_landed"), Wing->IsGrounded() && bRoom, FString::Printf(TEXT("grounded=%d room=%d"), Wing->IsGrounded(), bRoom));
			Player->SetActorLocation(Beside, false, nullptr, ETeleportType::TeleportPhysics);
			LookFrom(150.f, -8.f);
			Next();
		}
		break;
	case 5:
		if (StepTime > 1.5f) { Shoot(TEXT("play_04_saltwing")); }
		if (StepTime > 2.f)
		{
			Player->UseNearest();
			Report(TEXT("boards"), Player->GetVehicle() == Wing, TEXT("used the nearest thing"));
			Mark = Wing->GetActorLocation();
			Next();
		}
		break;
	case 6:   // climb, then cruise in a turn
		if (Player->GetVehicle() != Wing) { Finish(); return; }
		// The player's own tick passes on idle input, so steer after it.
		AddTickPrerequisiteActor(Player);
		Wing->AddTickPrerequisiteActor(this);
		Wing->Steer(StepTime > 5.f ? 1.f : 0.f, StepTime > 7.f ? 0.4f : 0.f, StepTime < 6.f ? 1.f : 0.f, false);
		LookFrom(StepTime < 8.f ? 145.f : 25.f, -10.f);
		Peak = FMath::Max(Peak, static_cast<float>(Wing->GetActorLocation().Z - Mark.Z));
		if (StepTime > 7.6f) { Shoot(TEXT("play_05_flying")); }
		if (StepTime > 11.f)
		{
			const float Travelled = FVector::Dist2D(Wing->GetActorLocation(), Mark);
			Report(TEXT("flies"), Peak > 3000.f && Travelled > 5000.f, FString::Printf(TEXT("climbed %.0f m, travelled %.0f m"), Peak * 0.01f, Travelled * 0.01f));
			const AScorePlayer* Score = AScorePlayer::Find(GetWorld());
			Report(TEXT("flight_music"), Score && Score->IsAudible() && Score->GetPieceName() == TEXT("S_Flight"), Score ? Score->GetPieceName() : TEXT("no score player"));
			Report(TEXT("no_exit_aloft"), !Player->Disembark(), TEXT("must stay aboard while aloft"));
			Next();
		}
		break;
	case 7:
		Wing->Steer(0.f, 0.f, 0.f, false);
		LookFrom(35.f, -14.f);
		if (StepTime > 1.5f) { Shoot(TEXT("play_06_over_city")); }
		if (StepTime > 3.f)
		{
			// Come down where it is known to be clear.
			Wing->SetActorLocation(Mark + FVector(0.f, 0.f, 1500.f), false, nullptr, ETeleportType::TeleportPhysics);
			Next();
		}
		break;
	case 8:
		Wing->Steer(0.f, 0.f, -1.f, false);
		LookFrom(140.f, -10.f);
		if (Wing->IsGrounded() || StepTime > 12.f)
		{
			Report(TEXT("lands"), Wing->IsGrounded(), FString::Printf(TEXT("after %.1f s, %.0f cm from take-off height"), StepTime, Wing->GetActorLocation().Z - Mark.Z));
			Player->UseNearest();
			Report(TEXT("steps_out"), Player->GetVehicle() == nullptr, TEXT("left the Saltwing"));
			Next();
		}
		break;
	case 9:
		if (StepTime > 1.2f) { Shoot(TEXT("play_07_landed")); }
		if (StepTime > 2.f)
		{
			Report(TEXT("on_foot_again"), Player->GetCharacterMovement()->IsMovingOnGround(), TEXT("standing on the ground"));
			if (ADayCycle* Cycle = ADayCycle::Find(GetWorld()))
			{
				Cycle->SetHour(22.f);
			}
			PlaceAtDoor(700.f);
			Next();
		}
		break;
	case 10:
		if (StepTime > 5.f) { Shoot(TEXT("play_08_night")); }
		if (StepTime > 6.f)
		{
			const AScorePlayer* Score = AScorePlayer::Find(GetWorld());
			Report(TEXT("night_music"), Score && Score->IsAudible() && Score->GetPieceName() == TEXT("S_Night"), Score ? Score->GetPieceName() : TEXT("no score player"));
			Finish();
		}
		break;
	default:
		break;
	}
}

void APlayDirector::Finish()
{
	Step = -1;
	UE_LOG(LogHalqavarPlay, Display, TEXT("HALQAVAR_PLAY DONE | %d failure(s)"), Failures);
	FPlatformMisc::RequestExit(false);
}
