#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PlayDirector.generated.h"

class AFlapwing;
class AHalqavarCharacter;
class AHingedDoor;

/**
 * Plays a short scripted session from the command line, then quits: -HalqavarPlayTest=<screenshot dir>
 * Walks at a closed door, opens it, walks in and out, boards the Saltwing, flies, lands and steps out.
 * Results are logged as "HALQAVAR_PLAY" lines.
 */
UCLASS()
class HALQAVAR_API APlayDirector : public AActor
{
	GENERATED_BODY()

public:
	APlayDirector();

	static bool IsRequested();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void Next();
	void Report(const TCHAR* Name, bool bPass, const FString& Detail);
	void Shoot(const TCHAR* Name);
	void PlaceAtDoor(float Outside);
	void WalkTowards(const FVector& Target);
	void LookFrom(float YawOffset, float Pitch);
	void Finish();

	UPROPERTY(Transient)
	TObjectPtr<AHalqavarCharacter> Player;
	UPROPERTY(Transient)
	TObjectPtr<AHingedDoor> Door;
	UPROPERTY(Transient)
	TObjectPtr<AFlapwing> Wing;

	FString ShotDir;
	int32 Step = 0;
	float StepTime = 0.f;
	bool bShot = false;
	FVector Mark = FVector::ZeroVector;
	float Peak = 0.f;
	int32 Failures = 0;
};
