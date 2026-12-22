#include "HalqavarGameMode.h"

#include "Engine/World.h"
#include "HalqavarCharacter.h"
#include "HalqavarHUD.h"
#include "VerificationDirector.h"

AHalqavarGameMode::AHalqavarGameMode()
{
	DefaultPawnClass = AHalqavarCharacter::StaticClass();
	HUDClass = AHalqavarHUD::StaticClass();
}

void AHalqavarGameMode::BeginPlay()
{
	Super::BeginPlay();
	if (AVerificationDirector::IsRequested())
	{
		GetWorld()->SpawnActor<AVerificationDirector>();
	}
}
