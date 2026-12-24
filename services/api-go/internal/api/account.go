package api

import (
	"net/http"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
)

func (a *API) getMe(w http.ResponseWriter, r *http.Request) error {
	me, err := a.Store.GetMe(r.Context(), userID(r))
	if err != nil {
		return err
	}
	return ok(w, me)
}

type profileRequest struct {
	DisplayName string   `json:"display_name" validate:"required,max=80"`
	HeightCm    *float64 `json:"height_cm" validate:"omitempty,min=50,max=272"`
	WeightKg    *float64 `json:"weight_kg" validate:"omitempty,min=20,max=500"`
	Goal        *string  `json:"goal" validate:"omitempty,oneof=general_fitness strength muscle_gain fat_loss"`
}

func (a *API) updateMe(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[profileRequest](w, r)
	if err != nil {
		return err
	}
	_, err = a.Store.UpdateProfile(r.Context(), store.UpdateProfileParams{
		UserID: userID(r), DisplayName: body.DisplayName,
		HeightCm: body.HeightCm, WeightKg: body.WeightKg, Goal: body.Goal,
	})
	if err != nil {
		return err
	}
	return a.getMe(w, r)
}

// deleteData xóa lịch sử tập, giáo án, kết quả phân tích và đưa hồ sơ về mặc định.
func (a *API) deleteData(w http.ResponseWriter, r *http.Request) error {
	if err := a.Store.DeleteAllData(r.Context(), userID(r)); err != nil {
		return err
	}
	return noContent(w)
}
