#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "HalqavarHUD.generated.h"

class ALandmarkMarker;

/** Canvas HUD: announces the place you have entered, and shows time, height and the controls. */
UCLASS()
class HALQAVAR_API AHalqavarHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	void ToggleHelp() { bShowHelp = !bShowHelp; }

	/** Hidden while verification screenshots are taken. */
	bool bHidden = false;

private:
	const ALandmarkMarker* FindCurrentPlace(const FVector& Location) const;
	void DrawLine(const FString& Text, float X, float Y, float Scale, const FLinearColor& Color, bool bCentered = false);

	UPROPERTY(Transient)
	TArray<TObjectPtr<ALandmarkMarker>> Landmarks;

	TWeakObjectPtr<const ALandmarkMarker> Current;
	double EnteredAt = 0.0;
	bool bShowHelp = true;
};
