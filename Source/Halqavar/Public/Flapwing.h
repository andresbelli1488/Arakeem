#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interactable.h"
#include "Flapwing.generated.h"

class UAudioComponent;
class UBoxComponent;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * The Saltwing, a flapping-wing aircraft. Flight is kinematic and forgiving: it can hover, and it slides along what it hits.
 * The pilot stays the possessed pawn and passes steering in, so there is one set of controls and one camera.
 */
UCLASS()
class HALQAVAR_API AFlapwing : public AActor, public IInteractable
{
	GENERATED_BODY()

public:
	AFlapwing();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual FVector GetUsePoint() const override { return GetActorLocation(); }
	virtual float GetUseRange() const override { return 480.f; }
	virtual FString GetPrompt() const override { return TEXT("Board the Saltwing"); }
	virtual void Use(AHalqavarCharacter& User) override;

	void SetPilot(AHalqavarCharacter* InPilot);

	/** Forward and Turn and Climb in -1..1; held until the next call or the next tick. */
	void Steer(float Forward, float Turn, float Climb, bool bBoost);

	bool IsGrounded() const { return bGrounded; }
	float GetSpeed() const { return Velocity.Size2D(); }
	float GetHeight() const;
	FTransform GetSeat() const;

	/** Finds standing room beside the hull for a capsule of this size. */
	bool FindExit(float Radius, float HalfHeight, const AActor* Leaver, FVector& OutLocation) const;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	TObjectPtr<UStaticMesh> BodyMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	TObjectPtr<UStaticMesh> LeftWingMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	TObjectPtr<UStaticMesh> RightWingMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	TObjectPtr<UStaticMesh> TailMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	TObjectPtr<USoundBase> WingSound;

	/** Hinge and seat positions in cm from the ground point under the hull. The left wing mirrors the right. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	FVector WingRoot = FVector(20.f, 95.f, 190.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	FVector TailRoot = FVector(-420.f, 0.f, 170.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flapwing")
	FVector Seat = FVector(120.f, 0.f, 120.f);

private:
	void MoveAndSlide(const FVector& Delta);
	void Animate(float DeltaSeconds, float Effort);

	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<UBoxComponent> Hull;
	/** Carries the visible parts, so banking never tilts the collision box. */
	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<USceneComponent> Frame;
	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<UStaticMeshComponent> LeftWing;
	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<UStaticMeshComponent> RightWing;
	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<UStaticMeshComponent> Tail;
	UPROPERTY(VisibleAnywhere, Category = "Flapwing")
	TObjectPtr<UAudioComponent> WingAudio;

	UPROPERTY(Transient)
	TObjectPtr<AHalqavarCharacter> Pilot;

	FVector Velocity = FVector::ZeroVector;
	FVector GroundNormal = FVector::UpVector;
	FVector Input = FVector::ZeroVector;   // forward, turn, climb
	bool bBoosting = false;
	bool bGrounded = false;
	float YawRate = 0.f;
	float FlapPhase = 0.f;
	float FlapStrength = 0.f;
};
