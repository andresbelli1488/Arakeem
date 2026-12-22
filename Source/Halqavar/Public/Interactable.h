#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "Interactable.generated.h"

class AHalqavarCharacter;

UINTERFACE()
class HALQAVAR_API UInteractable : public UInterface
{
	GENERATED_BODY()
};

/** Something the player can use with the Use key: a door, a vehicle. */
class HALQAVAR_API IInteractable
{
	GENERATED_BODY()

public:
	virtual FVector GetUsePoint() const = 0;
	/** How close the player must stand to the use point, in cm. */
	virtual float GetUseRange() const = 0;
	virtual FString GetPrompt() const = 0;
	virtual void Use(AHalqavarCharacter& User) = 0;
};
