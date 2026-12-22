#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "HalqavarCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class USpringArmComponent;
class UStaticMesh;
class UStaticMeshComponent;
class AFlapwing;
struct FInputActionValue;

/**
 * The explorer: a robed traveller seen in third or first person who walks, sprints, jumps, opens doors and flies the Saltwing,
 * or drifts in free flight. Input is built in code, so there are no input assets to maintain.
 */
UCLASS()
class HALQAVAR_API AHalqavarCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AHalqavarCharacter();

	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PawnClientRestart() override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	void SetFlying(bool bInFlying);
	bool IsFlyingFree() const { return bFlying; }

	/** Stands the pawn at a landmark's viewpoint. Leaves flight mode if there is ground to stand on. */
	void TravelTo(const class ALandmarkMarker& Landmark);

	void SetThirdPerson(bool bInThirdPerson);

	/** Takes the pilot's seat. The explorer stays the possessed pawn and steers the aircraft. */
	void Board(AFlapwing& InVehicle);
	/** Steps out beside the aircraft. Returns false while it is aloft or has no standing room next to it. */
	bool Disembark();
	AFlapwing* GetVehicle() const { return Vehicle; }
	bool IsAloftInVehicle() const;

	/** Uses the door or vehicle in reach, or leaves the vehicle. */
	void UseNearest();
	/** Text for the HUD: what the Use key would do now. Empty when nothing is in reach. */
	FString GetUsePrompt() const;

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
	void OnNextLandmark() { CycleLandmark(1); }
	void OnPreviousLandmark() { CycleLandmark(-1); }
	void CycleLandmark(int32 Step);
	void OnUse() { UseNearest(); }
	void OnToggleView();
	void OnToggleMusic();
	void OnReleaseMove() { MoveAxis = FVector2D::ZeroVector; }
	void OnReleaseRise() { RiseAxis = 0.f; }
	void ApplyView();
	void DressTraveller();
	AActor* FindUsable() const;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USpringArmComponent> Boom;

	/** Clothing, modelled around the standing body and pinned to these bones. */
	UPROPERTY(VisibleAnywhere)
	TArray<TObjectPtr<UStaticMeshComponent>> Outfit;

	UPROPERTY(Transient)
	TObjectPtr<AFlapwing> Vehicle;

	UPROPERTY(Transient)
	TWeakObjectPtr<AActor> Usable;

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
	bool bThirdPerson = true;
	FVector2D MoveAxis = FVector2D::ZeroVector;
	float RiseAxis = 0.f;
	float ScanCountdown = 0.f;
};
