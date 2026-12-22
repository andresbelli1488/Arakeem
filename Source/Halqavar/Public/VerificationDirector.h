#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VerificationDirector.generated.h"

class AHalqavarCharacter;
class ALandmarkMarker;

/**
 * Checks a real game session from the command line, then quits. Results are logged as "HALQAVAR_CHECK" lines.
 *   -HalqavarShots=<dir>    visit every landmark, save a screenshot and the average frame time there
 *   -HalqavarWalk           stand on every ground landmark, then walk the main route from gate to well
 *   -HalqavarHour=<0..24>   clock hour to use
 */
UCLASS()
class HALQAVAR_API AVerificationDirector : public AActor
{
	GENERATED_BODY()

public:
	AVerificationDirector();

	static bool IsRequested();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	enum class EPhase : uint8 { Warmup, Shots, Standing, Walking, Done };

	void EnterPhase(EPhase Next);
	void TickShots(float DeltaSeconds);
	void TickStanding();
	void TickWalking(float DeltaSeconds);
	void Report(const FString& Name, bool bPass, const FString& Detail);
	void Finish();
	AHalqavarCharacter* GetExplorer() const;

	UPROPERTY(Transient)
	TArray<TObjectPtr<ALandmarkMarker>> Landmarks;

	FString ShotDir;
	bool bWalk = false;
	EPhase Phase = EPhase::Warmup;
	int32 Index = 0;
	float PhaseTime = 0.f;
	float StepTime = 0.f;
	int32 StepFrames = 0;
	bool bStepStarted = false;
	bool bShotTaken = false;

	TArray<FVector> Route;
	float StuckTime = 0.f;
	float BestDistance = 0.f;
	int32 Failures = 0;
};
