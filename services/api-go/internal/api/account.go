package api

import (
	"errors"
	"net/http"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/auth"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
)

const refreshCookie = "refresh_token"

type registerRequest struct {
	Email       string `json:"email" validate:"required,email,max=254"`
	Password    string `json:"password" validate:"required,min=10,max=128"`
	DisplayName string `json:"display_name" validate:"required,max=80"`
}

type loginRequest struct {
	Email    string `json:"email" validate:"required,max=254"`
	Password string `json:"password" validate:"required,max=128"`
}

type tokenResponse struct {
	AccessToken string `json:"access_token"`
	ExpiresIn   int    `json:"expires_in"`
}

func (a *API) register(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[registerRequest](w, r)
	if err != nil {
		return err
	}
	tokens, err := a.Auth.Register(r.Context(), body.Email, body.Password, body.DisplayName)
	if err != nil {
		return err
	}
	return created(w, a.deliver(w, tokens))
}

func (a *API) login(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[loginRequest](w, r)
	if err != nil {
		return err
	}
	tokens, err := a.Auth.Login(r.Context(), body.Email, body.Password)
	if err != nil {
		return err
	}
	return ok(w, a.deliver(w, tokens))
}

func (a *API) refresh(w http.ResponseWriter, r *http.Request) error {
	cookie, err := r.Cookie(refreshCookie)
	if err != nil {
		return errUnauthorized
	}
	tokens, err := a.Auth.Refresh(r.Context(), cookie.Value)
	if err != nil {
		if errors.Is(err, auth.ErrInvalidToken) {
			a.setCookie(w, "", -1)
		}
		return err
	}
	return ok(w, a.deliver(w, tokens))
}

func (a *API) logout(w http.ResponseWriter, r *http.Request) error {
	cookie, err := r.Cookie(refreshCookie)
	if err != nil {
		return errUnauthorized
	}
	if err := a.Auth.Logout(r.Context(), cookie.Value); err != nil {
		return err
	}
	a.setCookie(w, "", -1)
	return noContent(w)
}

// deliver đặt refresh token vào cookie HttpOnly và chỉ trả access token trong body.
func (a *API) deliver(w http.ResponseWriter, tokens auth.Tokens) tokenResponse {
	a.setCookie(w, tokens.Refresh, int(auth.RefreshTTL.Seconds()))
	return tokenResponse{AccessToken: tokens.Access, ExpiresIn: int(auth.AccessTTL.Seconds())}
}

func (a *API) setCookie(w http.ResponseWriter, value string, maxAge int) {
	http.SetCookie(w, &http.Cookie{
		Name: refreshCookie, Value: value, MaxAge: maxAge, Path: "/",
		HttpOnly: true, Secure: a.SecureCookie, SameSite: http.SameSiteStrictMode,
	})
}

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

type deletionRequest struct {
	Password string `json:"password" validate:"required,max=128"`
}

func (a *API) deleteMe(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[deletionRequest](w, r)
	if err != nil {
		return err
	}
	if err := a.Auth.DeleteAccount(r.Context(), userID(r), body.Password); err != nil {
		return err
	}
	a.setCookie(w, "", -1)
	return noContent(w)
}
