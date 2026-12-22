#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ScorePlayer.generated.h"

class UAudioComponent;

/** Plays the original score, crossfading between day, night and flight pieces over a bed of wind. */
UCLASS()
class HALQAVAR_API AScorePlayer : public AActor
{
	GENERATED_BODY()

public:
	AScorePlayer();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void ToggleMusic() { bMusicOn = !bMusicOn; }
	bool IsMusicOn() const { return bMusicOn; }

	/** Name of the piece being faded up, for the HUD and the play test. */
	FString GetPieceName() const;
	bool IsAudible() const;

	static AScorePlayer* Find(const UWorld* World);

private:
	enum EPiece { Day, Night, Flight, PieceCount };

	UPROPERTY(VisibleAnywhere, Category = "Score")
	TArray<TObjectPtr<UAudioComponent>> Pieces;
	UPROPERTY(VisibleAnywhere, Category = "Score")
	TObjectPtr<UAudioComponent> Wind;

	float Levels[PieceCount] = {};
	int32 Current = Day;
	bool bMusicOn = true;
};
