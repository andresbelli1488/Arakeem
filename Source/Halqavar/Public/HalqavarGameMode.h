#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "HalqavarGameMode.generated.h"

/** Wires up the explorer pawn and HUD. Spawns the verification director when a -Halqavar* switch is present. */
UCLASS()
class HALQAVAR_API AHalqavarGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AHalqavarGameMode();

protected:
	virtual void BeginPlay() override;
};
