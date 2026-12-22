#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "HalqavarCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/** First-person explorer: walk, sprint and jump, or toggle free flight. Input is built in code, so there are no input assets to maintain. */
UCLASS()
class HALQAVAR_API AHalqavarCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AHalqavarCharacter();

	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PawnClientRestart() override;
	virtual void Tick(float DeltaSeconds) override;

	void SetFlying(bool bInFlying);
	bool IsFlyingFree() const { return bFlying; }

	/** Stands the pawn at a landmark's viewpoint. Leaves flight mode if there is ground to stand on. */
	void TravelTo(const class ALandmarkMarker& Landmark);

private:
	void BuildInput();
	UInputAction* MakeAction(const TCHAR* Name, uint8 ValueType);

	void OnMove(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnRise(const FInputActionValue& Value);
	void OnSprint(const FInputActionValue& Value);
	void OnToggleFly();
	void OnToggleHelp();
	void OnTime(const FInputActionValue& Value);
	void OnNextLandmark();
	void OnPreviousLandmark();
	void CycleLandmark(int32 Step);

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> Mapping;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UInputAction>> Actions;

	/** Last spot the pawn stood on walkable ground; used to recover from falling out of the world. */
	FVector LastSafeLocation = FVector::ZeroVector;
	bool bHasSafeLocation = false;
	bool bFlying = false;
	bool bSprinting = false;
	int32 LandmarkIndex = -1;
};
