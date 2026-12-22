#include "HalqavarGameMode.h"

#include "Engine/World.h"
#include "HalqavarCharacter.h"
#include "HalqavarHUD.h"
#include "PlayDirector.h"
#include "ScorePlayer.h"
#include "VerificationDirector.h"

AHalqavarGameMode::AHalqavarGameMode()
{
	DefaultPawnClass = AHalqavarCharacter::StaticClass();
	HUDClass = AHalqavarHUD::StaticClass();
}

void AHalqavarGameMode::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->SpawnActor<AScorePlayer>();
	if (APlayDirector::IsRequested())
	{
		GetWorld()->SpawnActor<APlayDirector>();
	}
	if (AVerificationDirector::IsRequested())
	{
		GetWorld()->SpawnActor<AVerificationDirector>();
	}
}
