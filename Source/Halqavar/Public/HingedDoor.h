#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interactable.h"
#include "HingedDoor.generated.h"

class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

/** A pair of door leaves. The actor stands at the middle of the threshold with +X facing outdoors. */
UCLASS()
class HALQAVAR_API AHingedDoor : public AActor, public IInteractable
{
	GENERATED_BODY()

public:
	AHingedDoor();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual FVector GetUsePoint() const override;
	virtual float GetUseRange() const override { return 260.f; }
	virtual FString GetPrompt() const override;
	virtual void Use(AHalqavarCharacter& User) override;

	bool IsFullyOpen() const { return Openness >= 1.f; }

	/** One leaf, hinged at its origin and extending along +Y. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	TObjectPtr<UStaticMesh> LeafMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	TObjectPtr<USoundBase> Sound;

	/** Clear width between the hinges, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	float Width = 190.f;

private:
	void Pose();
	void SetLeavesSolid(bool bSolid);

	UPROPERTY(VisibleAnywhere, Category = "Door")
	TObjectPtr<UStaticMeshComponent> LeftLeaf;

	UPROPERTY(VisibleAnywhere, Category = "Door")
	TObjectPtr<UStaticMeshComponent> RightLeaf;

	float Openness = 0.f;
	float Target = 0.f;
	float SwingSign = 1.f;
};
