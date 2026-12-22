#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DayCycle.generated.h"

class ADirectionalLight;
class APointLight;
class APostProcessVolume;
class UMaterialParameterCollection;

/** Drives the sun from a clock hour and fades the city's lamps in after dusk. */
UCLASS()
class HALQAVAR_API ADayCycle : public AActor
{
	GENERATED_BODY()

public:
	ADayCycle();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day")
	TObjectPtr<ADirectionalLight> Sun;

	/** Dim fill that stands in for moonlight while the sun is down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day")
	TObjectPtr<ADirectionalLight> Moon;

	/** Holds the scalar "Night" (0 day, 1 night) read by lamp and window materials. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day")
	TObjectPtr<UMaterialParameterCollection> CityParameters;

	/** Street and well lamps, lit only after dusk. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day")
	TArray<TObjectPtr<APointLight>> Lamps;

	/** Its darkest allowed exposure follows the clock, so shaded arcades do not bleach the street outside them by day. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day")
	TObjectPtr<APostProcessVolume> Grade;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day")
	float LampIntensity = 60.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Day", meta = (ClampMin = "0", ClampMax = "24"))
	float Hour = 8.f;

	UFUNCTION(BlueprintCallable, Category = "Day")
	void SetHour(float InHour);

	void AdvanceHours(float Delta) { SetHour(Hour + Delta); }

	static ADayCycle* Find(const UWorld* World);

	/** Sun elevation in degrees at an hour: 0 at 6 and 18, highest at noon, negative at night. */
	static float SunElevation(float InHour);

private:
	void Apply();
};
