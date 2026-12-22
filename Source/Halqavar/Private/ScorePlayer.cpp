#include "ScorePlayer.h"

#include "Components/AudioComponent.h"
#include "DayCycle.h"
#include "EngineUtils.h"
#include "HalqavarCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"

namespace
{
	constexpr float FadeSeconds = 4.f;
	constexpr float MusicVolume = 0.55f;
	constexpr float Silent = 0.001f;
	const TCHAR* const PieceNames[] = { TEXT("S_Day"), TEXT("S_Night"), TEXT("S_Flight") };

	USoundWave* FindSound(const TCHAR* Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/Play/Audio/%s.%s"), Name, Name);
		return LoadObject<USoundWave>(nullptr, *Path);
	}
}

AScorePlayer::AScorePlayer()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	auto AddTrack = [this](const TCHAR* Name)
	{
		UAudioComponent* Track = CreateDefaultSubobject<UAudioComponent>(Name);
		Track->SetupAttachment(RootComponent);
		Track->bAutoActivate = false;
		Track->bAllowSpatialization = false;
		Track->bIsUISound = true;
		return Track;
	};
	for (const TCHAR* Name : PieceNames)
	{
		Pieces.Add(AddTrack(Name));
	}
	Wind = AddTrack(TEXT("S_Wind"));
}

void AScorePlayer::BeginPlay()
{
	Super::BeginPlay();
	for (int32 Index = 0; Index < PieceCount; ++Index)
	{
		UAudioComponent* Piece = Pieces[Index];
		Piece->SetSound(FindSound(PieceNames[Index]));
		Piece->SetVolumeMultiplier(Silent);
		Piece->Play();
	}
	Wind->SetSound(FindSound(TEXT("S_Wind")));
	Wind->SetVolumeMultiplier(0.25f);
	Wind->Play();
}

void AScorePlayer::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const AHalqavarCharacter* Player = Cast<AHalqavarCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	const ADayCycle* Cycle = ADayCycle::Find(GetWorld());
	const bool bAloft = Player && Player->IsAloftInVehicle();
	const int32 Wanted = bAloft ? Flight : (Cycle && ADayCycle::SunElevation(Cycle->Hour) < 0.f ? Night : Day);
	if (Wanted != Current)
	{
		if (Levels[Wanted] <= 0.f)
		{
			Pieces[Wanted]->Play();   // a piece that has faded out starts again from its opening
		}
		Current = Wanted;
	}
	for (int32 Piece = 0; Piece < PieceCount; ++Piece)
	{
		const float Goal = bMusicOn && Piece == Current ? 1.f : 0.f;
		Levels[Piece] = FMath::FInterpConstantTo(Levels[Piece], Goal, DeltaSeconds, 1.f / FadeSeconds);
		// Square root keeps loudness steady through a crossfade.
		Pieces[Piece]->SetVolumeMultiplier(FMath::Max(Silent, MusicVolume * FMath::Sqrt(Levels[Piece])));
	}
	const float Height = Player ? FMath::Clamp(Player->GetActorLocation().Z / 30000.f, 0.f, 1.f) : 0.f;
	Wind->SetVolumeMultiplier(0.2f + 0.35f * Height);
}

FString AScorePlayer::GetPieceName() const
{
	return PieceNames[Current];
}

bool AScorePlayer::IsAudible() const
{
	return bMusicOn && Pieces[Current]->Sound && Pieces[Current]->IsPlaying() && Levels[Current] > 0.05f;
}

AScorePlayer* AScorePlayer::Find(const UWorld* World)
{
	TActorIterator<AScorePlayer> It(World);
	return It ? *It : nullptr;
}
